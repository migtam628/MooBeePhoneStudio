"""Fixed native diagnostic worker; no general Python or shell interface."""
import json
import os
import shutil
import sys
import threading

import android_service
import moobee_android_health as health


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if args != ['--authorized-unlocked']:
        return 2
    cancelled = threading.Event()

    def watch():
        try:
            os.read(0, 1)
        finally:
            cancelled.set()

    threading.Thread(target=watch, daemon=True).start()

    def guarded(*args):
        if cancelled.is_set():
            raise ValueError('cancelled')
        result = health.run(*args)
        if cancelled.is_set():
            raise ValueError('cancelled')
        return result

    adb = shutil.which('adb')
    report = android_service.inspect(adb, True, guarded)
    if cancelled.is_set():
        return 3
    print(json.dumps(report, ensure_ascii=True), flush=True)
    # A valid structured diagnostic is not a process failure.
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
