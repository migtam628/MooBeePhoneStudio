"""Interactive, read-only IOKit notification acceptance probe; no device scans."""
import argparse
import json
import sys
import time
from mac_hotplug import MacHotplug


def wait_event(watcher, timeout=15, *, clock=time.monotonic, sleep=time.sleep):
    end = clock() + timeout
    while clock() < end:
        if not watcher.available:
            return False
        if watcher.drain():
            return True
        sleep(0.05)
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--authorized', action='store_true', help='Confirm permission to test the connected device')
    args = parser.parse_args()
    if not args.authorized or sys.platform != 'darwin':
        parser.error('Owner authorization and macOS are required')
    watcher = MacHotplug()
    try:
        if not watcher.ready.wait(5) or not watcher.available:
            print(json.dumps({'registration': False}))
            return 2
        results = {'registration': True, 'device_identity_verified': False, 'inventory_polling': False}
        for key, instruction in [('disconnect_event','Disconnect'),('reconnect_event','Reconnect')]:
            input('Keep other USB devices unchanged. Press Enter, then '+instruction+' the test phone: ')
            watcher.drain()
            print(instruction+' now.', flush=True)
            results[key] = wait_event(watcher)
        print(json.dumps(results, indent=2))
        return 0 if results['disconnect_event'] and results['reconnect_event'] else 1
    finally:
        watcher.close()


if __name__ == '__main__':
    raise SystemExit(main())
