"""Technician-led USB cable acceptance; read-only host inventory, no ADB."""
import argparse
from collections import Counter
import json
import sys
from engine import usb_scan


def snapshot(scan=usb_scan):
    """Return only a status and coarse USB descriptor multiset, never serials."""
    try:
        rows, status = scan()
        if status != 'ok' or not isinstance(rows, list):
            return None
        keys = []
        for row in rows:
            vid, pid = row['vid'], row['pid']
            if (not isinstance(vid, str) or not isinstance(pid, str)
                    or len(vid) != 4 or len(pid) != 4
                    or any(c not in '0123456789abcdefABCDEF' for c in vid + pid)):
                return None
            keys.append((vid.lower(), pid.lower()))
        return Counter(keys)
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return None


def assess(connected, disconnected, reconnected):
    result = {'schema': 'moobee-usb-cable-check-v1',
              'device_identity_verified': False, 'device_modified': False,
              'adb_used': False, 'recovery_verified': False,
              'counts': [None if s is None else sum(s.values())
                         for s in (connected, disconnected, reconnected)]}
    if any(s is None for s in (connected, disconnected, reconnected)):
        result['outcome'] = 'inventory_unavailable'
    elif connected == disconnected == reconnected:
        result['outcome'] = 'no_observed_change'
    elif (sum((connected - disconnected).values()) == 1
          and not disconnected - connected and reconnected == connected):
        result['outcome'] = 'consistent_cable_cycle'
    else:
        result['outcome'] = 'ambiguous_change'
    return result


PROMPTS = {
    'en': ('Connect the test phone and keep all other USB devices unchanged. Press Enter when stable: ',
           'Disconnect only the test phone. Press Enter when stable: ',
           'Reconnect only the test phone. Press Enter when stable: '),
    'es': ('Conecte el teléfono de prueba y no cambie otros dispositivos USB. Pulse Enter cuando esté estable: ',
           'Desconecte solo el teléfono de prueba. Pulse Enter cuando esté estable: ',
           'Reconecte solo el teléfono de prueba. Pulse Enter cuando esté estable: '),
}


def main(argv=None, *, scan=usb_scan, prompt=input):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--authorized', action='store_true')
    parser.add_argument('--lang', choices=PROMPTS, default='en')
    args = parser.parse_args(argv)
    if not args.authorized:
        parser.error('Owner authorization is required')
    samples = []
    try:
        for question in PROMPTS[args.lang]:
            print(question, end='', file=sys.stderr, flush=True)
            prompt()
            samples.append(snapshot(scan))
    except (EOFError, KeyboardInterrupt):
        print(json.dumps({'outcome': 'cancelled'}))
        return 2
    result = assess(*samples)
    print(json.dumps(result, indent=2))
    return 0 if result['outcome'] == 'consistent_cable_cycle' else 1


if __name__ == '__main__':
    raise SystemExit(main())
