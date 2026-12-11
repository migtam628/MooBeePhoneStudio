"""Offline acceptance review for owner-authorized mobile recovery reports."""
import argparse
import json
from pathlib import Path

MAX_BYTES = 1024 * 1024


def review(report):
    if not isinstance(report, dict):
        raise ValueError('Expected a JSON object')
    if report.get('authorization_attested') is not True:
        raise ValueError('Owner authorization attestation missing')
    if report.get('frp_removed') is not False or report.get('device_modified') is not False:
        raise ValueError('Unexpected device modification or FRP removal claim')
    if report.get('frp_status') != 'not_determined':
        raise ValueError('FRP status must not be inferred')
    statuses = {}
    for key in ('usb', 'adb'):
        state = report.get(key + '_status')
        if state not in ('ok', 'missing', 'unavailable', 'unsupported'):
            raise ValueError('Invalid inventory status: ' + key)
        entries = report.get(key)
        if not isinstance(entries, list) or not all(isinstance(x, dict) for x in entries):
            raise ValueError('Invalid inventory: ' + key)
        if state != 'ok' and entries:
            raise ValueError('Inventory conflicts with scan status: ' + key)
        statuses[key] = ('observed' if entries else 'empty') if state == 'ok' else state
    return {
        'report_review': 'pass',
        'usb_inventory': statuses['usb'],
        'adb_inventory': statuses['adb'],
        'physical_acceptance': 'requires_technician_verification',
        'frp_status': 'not_determined',
        'recovery_route': 'official_account_recovery_or_manufacturer_support',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report', type=Path)
    args = parser.parse_args()
    try:
        with args.report.open('rb') as f:
            raw = f.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError('Report exceeds 1 MiB')
        result = review(json.loads(raw))
    except (OSError, ValueError, RecursionError):
        print('Report rejected: invalid, inconsistent, oversized or unreadable input.')
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
