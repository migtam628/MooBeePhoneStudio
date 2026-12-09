"""Fixed read-only diagnostics for a normally unlocked, authorized USB phone."""
import argparse
import json
import re
import shutil
import subprocess
import sys

import moobee_android_health as health

PROPERTIES = {
    'manufacturer': 'ro.product.manufacturer',
    'model': 'ro.product.model',
    'android_version': 'ro.build.version.release',
    'security_patch': 'ro.build.version.security_patch',
    'build_id': 'ro.build.id',
    'baseband': 'gsm.version.baseband',
}
ERRORS = (OSError, subprocess.SubprocessError, UnicodeError, ValueError)
PACKAGE = re.compile(r'[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z0-9_]+)+')



def battery_detail(text):
    """Optional fields from the existing read-only battery response.

    Never guess cycle count, capacity or battery condition from missing fields.
    """
    if not isinstance(text, str) or len(text) > 65536 or 'UPDATES STOPPED' in text.upper():
        return {}
    numbers = {'charge counter': ('charge_counter_uah', 100_000_000),
               'cycle count': ('cycle_count', 100_000)}
    booleans = {'ac powered': 'ac_powered', 'usb powered': 'usb_powered',
                'wireless powered': 'wireless_powered', 'present': 'present'}
    result, seen = {}, set()
    for line in text.splitlines():
        key, sep, value = line.strip().partition(':')
        key, value = key.lower(), value.strip()
        if not sep or key not in numbers and key not in booleans:
            continue
        field = numbers[key][0] if key in numbers else booleans[key]
        if field in seen:
            result.pop(field, None)
            continue
        seen.add(field)
        if key in numbers and re.fullmatch(r'[0-9]{1,9}', value):
            if int(value) <= numbers[key][1]:
                result[field] = int(value)
        elif key in booleans and value in ('true', 'false'):
            result[field] = value == 'true'
    return result

def selected_usb(text):
    rows = [line.split() for line in text.splitlines()
            if line.strip() and not line.startswith(('List of devices', '*'))]
    if len(rows) != 1:
        return None
    row = rows[0]
    if len(row) < 3 or row[1] != 'device' or not re.fullmatch(r'[A-Za-z0-9._-]{1,128}', row[0]):
        return None
    if not any(x.startswith('usb:') and len(x)>4 for x in row[2:]):
        return None
    return row[0]


# Optional performance fields: no identifiers, network addresses or security state.
PERFORMANCE_QUERIES = (('getprop', 'ro.product.cpu.abi'), ('cat', '/proc/meminfo'))


def parse_memory(text):
    if not isinstance(text, str) or len(text) > 65536:
        return {}
    fields = {'MemTotal': 'ram_total_bytes', 'MemAvailable': 'ram_available_bytes'}
    values, seen = {}, set()
    for line in text.splitlines():
        key, sep, raw = line.partition(':')
        if not sep or key not in fields:
            continue
        if key in seen:
            return {}
        seen.add(key)
        match = re.fullmatch(r'\s*([0-9]{1,10})\s+kB\s*', raw)
        if not match:
            return {}
        values[fields[key]] = int(match.group(1)) * 1024
    total = values.get('ram_total_bytes', 0)
    if not 0 < total <= 1024**4 or values.get('ram_available_bytes', 0) > total:
        return {}
    return values


def parse_app_versions(text, packages):
    """Only version codes for the already observed ordinary third-party set."""
    if not isinstance(text, str) or len(text) > 524288:
        return None
    allowed = set(packages)
    result = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        match = re.fullmatch(r'package:([A-Za-z][A-Za-z0-9_.]{0,254}) versionCode:([0-9]{1,16})', line)
        if not match:
            return None
        name, number = match.groups()
        code = int(number)
        if name not in allowed or name in result or code > 9007199254740991:
            return None
        result[name] = code
    return result if set(result) == allowed else None


def performance_details(adb, serial, pinned):
    detail = {}
    try:
        abi = pinned(adb, '-s', serial, 'shell', *PERFORMANCE_QUERIES[0]).strip()
        if abi in ('arm64-v8a', 'armeabi-v7a', 'armeabi', 'x86', 'x86_64', 'riscv64'):
            detail['cpu_abi'] = abi
    except ERRORS:
        pass
    try:
        detail.update(parse_memory(pinned(adb, '-s', serial, 'shell', *PERFORMANCE_QUERIES[1])))
    except ERRORS:
        pass
    return detail


def inspect(adb, confirmed, runner=health.run):
    report = {'schema': 'moobee.android.service.v1', 'status': 'not_started',
              'authorization_attested': confirmed is True, 'health': None,
              'metadata': {}, 'apps': None, 'device_modified': False,
              'frp_status': 'not_determined'}
    if confirmed is not True:
        report['status'] = 'normal_unlocked_authorization_required'
        return report
    if not adb:
        report['status'] = 'adb_not_installed'
        return report
    try:
        listing = runner(adb, 'devices', '-l')
        serial = selected_usb(listing)
        if not serial:
            report['status'] = 'authorized_usb_connection_required'
            return report
    except ERRORS:
        report['status'] = 'diagnostic_failed'
        return report

    # Pin all queries to the same selected USB record; never accept a UI command.
    changed = False

    def pinned(executable, *args):
        nonlocal changed
        if changed:
            raise ValueError('device changed')
        if executable != adb:
            raise ValueError('executable')
        current = runner(adb, 'devices', '-l')
        if selected_usb(current) != serial:
            changed = True
            raise ValueError('device changed')
        if args == ('devices', '-l'):
            return current
        if args[:3] != ('-s', serial, 'shell'):
            raise ValueError('scope')
        allowed = [('dumpsys', 'battery'), ('df', '-k', '/data'), ('df', '-k'),
                   ('pm', 'list', 'packages', '-3'), ('pm', 'list', 'packages', '-3', '--show-versioncode')]
        allowed += [('getprop', prop) for prop in PROPERTIES.values()]
        allowed += list(PERFORMANCE_QUERIES)
        if args[3:] not in allowed:
            raise ValueError('operation')
        response = runner(adb, *args)
        if args[3:] == ('dumpsys', 'battery'):
            detail = battery_detail(response)
            if detail:
                report['battery_detail'] = detail
        return response

    try:
        report['health'] = health.inspect(adb, True, pinned)
        for key, prop in PROPERTIES.items():
            try:
                value = pinned(adb, '-s', serial, 'shell', 'getprop', prop).strip()
                if value and len(value) <= 256 and all(c.isprintable() for c in value):
                    report['metadata'][key] = value
            except ERRORS:
                continue
        try:
            raw = pinned(adb, '-s', serial, 'shell', 'pm', 'list', 'packages', '-3')
            lines = [line for line in raw.splitlines() if line.strip()]
            rows = [line.removeprefix('package:') for line in lines]
            if all(line.startswith('package:') for line in lines) and len(rows) <= 2000 and all(len(x)<=255 and PACKAGE.fullmatch(x) for x in rows):
                report['apps'] = sorted(set(rows))
        except ERRORS:
            pass
        if report['apps']:
            try:
                versions = parse_app_versions(pinned(adb, '-s', serial, 'shell', 'pm', 'list', 'packages', '-3', '--show-versioncode'), report['apps'])
                if versions is not None:
                    report['app_versions'] = versions
            except ERRORS:
                pass
        performance = performance_details(adb, serial, pinned)
        if performance:
            report['performance'] = performance
        if changed or selected_usb(runner(adb, 'devices', '-l')) != serial:
            raise ValueError('device changed')
    except ERRORS:
        report.pop('battery_detail', None)
        report.pop('performance', None)
        report.pop('app_versions', None)
        report.update(status='device_changed_or_failed', health=None, metadata={}, apps=None)
        return report
    if report['health']['battery_status'] != 'ok':
        report.pop('battery_detail', None)
    complete = report['health']['status'] == 'ok' and len(report['metadata']) == len(PROPERTIES) and report['apps'] is not None
    any_result = report['health']['status'] in ('ok', 'partial') or bool(report['metadata']) or report['apps'] is not None or bool(report.get('performance'))
    report['status'] = 'ok' if complete else 'partial' if any_result else 'diagnostic_failed'
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--authorized-unlocked', action='store_true',
                        help='Confirm normal unlocked use, owner permission and existing USB debugging approval')
    args = parser.parse_args()
    report = inspect(shutil.which('adb'), args.authorized_unlocked)
    print(json.dumps(report, ensure_ascii=True))
    return 0 if report['status'] == 'ok' else 1


if __name__ == '__main__':
    sys.exit(main())
