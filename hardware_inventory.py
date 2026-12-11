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
import interface_inventory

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


def mac_mtp_label_count(raw):
    """Count USB product labels mentioning MTP; never infer protocol support.

    System Profiler may omit devices. Return None for malformed or unavailable
    inventory, and never retain product names, serials, paths or identifiers.
    """
    if not isinstance(raw, str) or len(raw) > 8_000_000:
        return None
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get('SPUSBDataType'), list):
        return None
    pending = list(data['SPUSBDataType'])
    count = visited = 0
    while pending:
        node = pending.pop()
        visited += 1
        if visited > 100_000 or not isinstance(node, dict):
            return None
        children = node.get('_items', [])
        if not isinstance(children, list):
            return None
        pending.extend(children)
        # Bus headings are not device records. Only consider standard USB
        # product records with both identifiers and a bounded textual label.
        label = node.get('_name')
        if (isinstance(label, str) and len(label) <= 256 and
                all(isinstance(node.get(k), str) and
                    re.match(r'^0x[0-9a-fA-F]{4}(?:\s|$)', node[k])
                    for k in ('vendor_id', 'product_id')) and
                re.search(r'\bMTP\b|\bmedia transfer protocol\b', label, re.I)):
            count += 1
    return count


def portable_inventory(osname):
    if osname == 'Darwin':
        # Fixed host query, no USB interface claims or protocol sessions.
        raw = run(['/usr/sbin/system_profiler', '-json', 'SPUSBDataType'], 30)
        count = mac_mtp_label_count(raw)
        return portable('label_hints' if count is not None else 'unavailable',
                        'macos_usb_product_labels', count)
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
        elif adb_status == 'ok':
            android['connection'] = 'no_recognized_device'
    # A technician observation is not an independent mode or security-state check.
    return {'schema': 'moobee.hardware.inventory.v1', 'os': osname,
            'authorization_attested': True, 'observed_screen': observed,
            'usb': {'status': status, 'count': count},
            'portable': portable_inventory(osname), 'android': android,
            'interfaces': interface_inventory.collect(osname,
                observed == 'normal_unlocked' and android['connection'] == 'authorized_normal_connection'),
            'device_identity_verified': False, 'recovery_verified': False,
            'device_modified': False, 'frp_status': 'not_determined'}


def summary_text(report, lang='en'):
    """Human-readable coarse host report, independent of JSON schema."""
    if lang not in ('en', 'es'):
        raise ValueError('Invalid language')
    es = lang == 'es'
    usb = report['usb']
    portable_data = report['portable']
    android = report['android']
    not_available = 'No disponible' if es else 'Unavailable'
    states = {
        'unknown': ('Not assessed', 'No evaluado'),
        'not_normal_authorized': ('Normal authorized connection not established', 'Conexión normal autorizada no establecida'),
        'authorized_normal_connection': ('Normal authorized connection reported', 'Conexión normal autorizada indicada'),
        'ambiguous': ('Multiple devices; ambiguous', 'Varios dispositivos; ambiguo'),
        'no_recognized_device': ('No recognized device in listing', 'Sin dispositivo reconocido en el listado'),
    }
    connection = states.get(android['connection'], states['unknown'])[int(es)]
    count = lambda x: str(x) if type(x) is int else not_available
    return '\n'.join([
        'Inventario de hardware (solo lectura)' if es else 'Hardware inventory (read-only)',
        ('Dispositivos USB detectados: ' if es else 'Detected USB inventory entries: ') + count(usb['count']),
        ('Indicadores de dispositivo portátil: ' if es else 'Portable-device hints: ') + count(portable_data['count']),
        ('Interfaces de imagen del equipo: ' if es else 'Host imaging-class interfaces: ') + count(report.get('interfaces', {}).get('imaging_class_count')),
        'Los indicadores no verifican una sesión MTP.' if es else 'Hints do not verify an MTP session.',
        ('ADB: ' + connection),
        ('Modelo indicado: ' if es else 'Reported model: ') + (android['model'] or not_available),
        'Identidad y recuperación no verificadas.' if es else 'Identity and recovery not verified.',
    ])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--authorized', action='store_true')
    parser.add_argument('--observed', choices=OBSERVATIONS, default='unknown',
                        help='Technician observation; normal_unlocked permits ADB device listing only')
    parser.add_argument('--format', choices=('json','text'), default='json')
    parser.add_argument('--lang', choices=('en','es'), default='en')
    args = parser.parse_args(argv)
    if not args.authorized:
        parser.error('Owner authorization required')
    report = collect(args.authorized, args.observed)
    print(summary_text(report, args.lang) if args.format == 'text' else json.dumps(report, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
