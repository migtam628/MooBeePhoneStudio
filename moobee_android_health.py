#!/usr/bin/env python3
"""MooBee Android Health v1.2: read-only diagnostics for normally unlocked, authorized USB Android devices."""
import argparse
import json
import re
import shutil
import subprocess
import sys


def run(adb, *args):
    return subprocess.run([adb, *args], capture_output=True, text=True,
                          timeout=10, check=True).stdout


def parse_battery(text):
    fields = {'level': 'level_percent', 'temperature': 'temperature_c',
              'voltage': 'voltage_mv', 'health': 'health_code', 'status': 'status_code'}
    result = {v: None for v in fields.values()}
    for line in text.splitlines():
        key, sep, raw = line.strip().partition(':')
        if sep and key in fields and re.fullmatch(r'-?\d{1,8}', raw.strip()):
            n = int(raw)
            if key == 'level' and not 0 <= n <= 100:
                continue
            result[fields[key]] = n / 10 if key == 'temperature' else n
    health = {1:'unknown',2:'good',3:'overheat',4:'dead',5:'over_voltage',6:'unspecified_failure',7:'cold'}
    result['health'] = health.get(result['health_code'])
    return result


def storage_result(text):
    """Parse df -k output; do not infer storage for a different mount."""
    pending = False
    found = []
    target_seen = False
    for line in text.splitlines():
        cols = line.split()
        if not cols:
            pending = False
            continue
        if len(cols) == 1:
            pending = not cols[0].startswith(('df:', 'Filesystem'))
            continue
        if pending and len(cols) == 5:
            cols = ['<wrapped-filesystem>', *cols]
        pending = False
        if cols[-1] != '/data':
            continue
        target_seen = True
        if len(cols) != 6 or not all(re.fullmatch(r'\d{1,18}', c) for c in cols[1:4]) or not re.fullmatch(r'\d{1,3}%', cols[4]):
            continue
        total, used, available = map(int, cols[1:4])
        if total > 0 and 0 <= used <= total and 0 <= available <= total and used + available <= total:
            found.append({'total_bytes': total*1024, 'used_bytes': used*1024, 'available_bytes': available*1024})
    if len(found) == 1:
        return found[0], 'ok'
    if len(found) > 1:
        return None, 'ambiguous_data_mount'
    return None, 'unexpected_data_format' if target_seen else 'data_mount_not_reported'


def parse_storage(text):
    return storage_result(text)[0]


def inspect(adb, confirmed, runner=run):
    report = {'schema':'moobee.android.health.v1','status':'not_started', 'battery':None,'storage':None,
              'device_modified':False,'frp_status':'not_determined',
              'battery_status':'not_requested','storage_status':'not_requested',
              'storage_source':None}
    if not confirmed:
        report['status']='normal_unlocked_authorization_required'
        return report
    if not adb:
        report['status']='adb_not_installed'
        return report
    try:
        rows = [line.split() for line in runner(adb,'devices','-l').splitlines()
                if line.strip() and not line.startswith(('List of devices','*'))]
        if len(rows) != 1:
            report['status']='no_device' if not rows else 'ambiguous_inventory'
            return report
        row = rows[0]
        if len(row) < 3 or row[1] != 'device' or not re.fullmatch(r'[A-Za-z0-9._-]{1,128}',row[0]) or not any(x.startswith('usb:') and len(x)>4 for x in row[2:]):
            report['status']='authorized_usb_connection_required'
            return report
        serial = row[0]
    except (OSError, subprocess.SubprocessError, UnicodeError):
        report['status']='diagnostic_failed'
        return report
    try:
        report['battery']=parse_battery(runner(adb,'-s',serial,'shell','dumpsys','battery'))
        report['battery_status']='ok' if report['battery']['level_percent'] is not None else 'unexpected_battery_format'
    except (OSError, subprocess.SubprocessError, UnicodeError):
        report['battery_status']='query_failed'
    try:
        report['storage'], report['storage_status']=storage_result(runner(adb,'-s',serial,'shell','df','-k','/data'))
        if report['storage_status']=='ok':
            report['storage_source']='direct_data_mount'
        elif report['storage_status']=='data_mount_not_reported':
            # Some Android mount namespaces resolve a path to an alternate label.
            # Use the complete filesystem summary and accept only an exact /data row.
            # Never return other mount details or add overlapping filesystem totals.
            report['storage'], report['storage_status']=storage_result(runner(adb,'-s',serial,'shell','df','-k'))
            if report['storage_status']=='ok':
                report['storage_source']='filesystem_summary_data_mount'
    except subprocess.TimeoutExpired:
        report['storage_status']='query_timeout'
    except (OSError, subprocess.SubprocessError, UnicodeError):
        report['storage_status']='query_failed'
    states=(report['battery_status'],report['storage_status'])
    report['status']='ok' if states==('ok','ok') else 'partial' if 'ok' in states else 'diagnostic_failed'

    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--authorized-unlocked',action='store_true',help='Confirm ownership permission, normal unlocked home screen and existing USB debugging approval')
    args=parser.parse_args()
    report=inspect(shutil.which('adb'),args.authorized_unlocked)
    print(json.dumps(report,indent=2))
    return 0 if report['status']=='ok' else 1


if __name__=='__main__':
    sys.exit(main())
