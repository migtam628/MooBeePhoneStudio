"""Fixed native diagnostic worker; no general Python or shell interface."""
import json
import os
from pathlib import Path
import stat
import sys
import threading

import android_service
import moobee_android_health as health


def adb_candidates(platform, home):
    """Conventional installation paths only, never current directory or PATH."""
    if platform == 'darwin':
        return (home / 'Library/Android/sdk/platform-tools/adb',
                Path('/opt/homebrew/bin/adb'), Path('/usr/local/bin/adb'), Path('/usr/bin/adb'))
    if platform == 'linux':
        return (home / 'Android/Sdk/platform-tools/adb',
                Path('/usr/bin/adb'), Path('/usr/local/bin/adb'))
    if platform == 'win32':
        return (home / 'AppData/Local/Android/Sdk/platform-tools/adb.exe',)
    return ()


def resolve_adb():
    # Explicitly empty PATH is the packaging smoke-test isolation convention.
    if os.environ.get('PATH') == '':
        return None
    try:
        candidates = adb_candidates(sys.platform, Path.home())
    except (OSError, RuntimeError):
        return None
    for candidate in candidates:
        try:
            if not candidate.is_absolute():
                continue
            path = candidate.resolve(strict=True)
            info = path.stat()
            if not stat.S_ISREG(info.st_mode) or not os.access(path, os.X_OK):
                continue
            if sys.platform != 'win32' and info.st_mode & 0o022:
                continue
            return str(path)
        except (OSError, RuntimeError):
            continue
    return None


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

    adb = resolve_adb()
    report = android_service.inspect(adb, True, guarded)
    if cancelled.is_set():
        return 3
    print(json.dumps(report, ensure_ascii=True), flush=True)
    # A valid structured diagnostic is not a process failure.
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
