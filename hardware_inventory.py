"""Host-only portable-device inventory and authorized normal-use Android diagnostics.

No MTP sessions, device files, USB control transfers or recovery commands.
"""
import argparse
import json
import platform
import re
import shutil
from engine import run, usb_scan, parse_devices
from frp import normalize_model

OBSERVATIONS = ('unknown', 'normal_unlocked', 'recovery_screen', 'verification_screen')


def portable(status, source, count=None):
    return {'status': status, 'source': source, 'count': count,
            'mtp_session_verified': False, 'device_access_verified': False}


def linux_mtp_count(raw):
    """Count host-classified MTP USB devices, never retain paths or IDs."""
    if not isinstance(raw, str) or not raw.strip():
        return None
    count = 0
    usb_records = 0
    for block in re.split(r'\n\s*\n', raw):
        fields = set(block.splitlines())
        if 'E: SUBSYSTEM=usb' not in fields or 'E: DEVTYPE=usb_device' not in fields:
            continue
        usb_records += 1
        if 'E: ID_MTP_DEVICE=1' in fields:
            count += 1
    return count if usb_records else None


def portable_inventory(osname):
    if osname == 'Linux':
        exe = shutil.which('udevadm')
        if not exe:
            return portable('unavailable', 'udev_mtp_metadata')
        count = linux_mtp_count(run([exe, 'info', '--export-db'], 15))
        return portable('host_metadata' if count is not None else 'unavailable',
                        'udev_mtp_metadata', count)
    if osname == 'Windows':
        exe = shutil.which('powershell.exe')
        if not exe:
            return portable('unavailable', 'windows_wpd')
        # WPD encompasses more than MTP; do not label this as an MTP count.
        raw = run([exe, '-NoProfile', '-NonInteractive', '-Command',
                   "$ErrorActionPreference='Stop'; @(Get-PnpDevice -PresentOnly | Where-Object { $_.Class -eq 'WPD' }).Count"], 30)
        if not isinstance(raw, str) or not re.fullmatch(r'[0-9]{1,8}', raw.strip()):
            return portable('unavailable', 'windows_wpd')
        return portable('host_metadata', 'windows_wpd', int(raw.strip()))
    return portable('unsupported', 'no_host_metadata_adapter')


def adb_inventory():
    """Existing ADB listing parser only; no shell, pairing or device commands."""
    exe = shutil.which('adb')
    if not exe:
        return [], 'missing'
    raw = run([exe, 'devices', '-l'], 15)
    if not isinstance(raw, str) or 'List of devices attached' not in raw.splitlines():
        return [], 'unavailable'
    return parse_devices(raw), 'ok'


def collect(authorized, observed='unknown'):
    if authorized is not True:
        raise PermissionError('Owner authorization required')
    if observed not in OBSERVATIONS:
        raise ValueError('Invalid observation')
    osname = platform.system()
    rows, status = usb_scan()
    # Report only coarse counts. Never correlate portable-device or USB entries
    # with a specific Android device or treat them as proof of access.
    count = len(rows) if status == 'ok' else None
    android = {'status': 'not_requested', 'model': None, 'connection': 'unknown',
               'model_reference_match': None}
    if observed == 'normal_unlocked':
        devices, adb_status = adb_inventory()
        android['status'] = adb_status
        if adb_status == 'ok' and len(devices) == 1:
            row = devices[0]
            if row.get('state') == 'device':
                model = normalize_model(row.get('model'))
                android.update(connection='authorized_normal_connection', model=model,
                               model_reference_match=model == 'SM-A135U' if model else None)
            else:
                android['connection'] = 'not_normal_authorized'
        elif adb_status == 'ok' and len(devices) > 1:
            android['connection'] = 'ambiguous'
    # A technician observation is not an independent mode or security-state check.
    return {'schema': 'moobee.hardware.inventory.v1', 'os': osname,
            'authorization_attested': True, 'observed_screen': observed,
            'usb': {'status': status, 'count': count},
            'portable': portable_inventory(osname), 'android': android,
            'device_identity_verified': False, 'recovery_verified': False,
            'device_modified': False, 'frp_status': 'not_determined'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--authorized', action='store_true')
    parser.add_argument('--observed', choices=OBSERVATIONS, default='unknown',
                        help='Technician observation; normal_unlocked permits ADB device listing only')
    args = parser.parse_args(argv)
    if not args.authorized:
        parser.error('Owner authorization required')
    print(json.dumps(collect(args.authorized, args.observed), indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
