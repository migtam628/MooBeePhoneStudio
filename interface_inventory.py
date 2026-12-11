"""Coarse host imaging-interface inventory for normal authorized use only.

No interface opens, control transfers, endpoint details, or per-device correlation.
"""
import plistlib
import re
from xml.parsers.expat import ExpatError
from pathlib import Path
from engine import run


def result(status, source, count=None):
    return {'status': status, 'source': source, 'imaging_class_count': count,
            'mtp_capability_verified': False, 'device_access_verified': False}


def mac_count(raw):
    if not isinstance(raw, str) or len(raw) > 8_000_000:
        return None
    try:
        roots = plistlib.loads(raw.encode('utf-8'))
    except (ValueError, TypeError, OverflowError, RecursionError, ExpatError, plistlib.InvalidFileException):
        return None
    if not isinstance(roots, list):
        return None
    pending = list(roots)
    count = visited = 0
    while pending:
        node = pending.pop()
        visited += 1
        if visited > 100_000 or not isinstance(node, dict):
            return None
        children = node.get('IORegistryEntryChildren', [])
        if not isinstance(children, list):
            return None
        pending.extend(children)
        if 'bInterfaceClass' in node:
            value = node['bInterfaceClass']
            if type(value) is not int or not 0 <= value <= 255:
                return None
            count += int(value == 6)
    return count


def linux_count(root=Path('/sys/bus/usb/devices')):
    try:
        if not root.is_dir():
            return None
        count = 0
        for path in root.glob('*/bInterfaceClass'):
            value = path.read_text(encoding='ascii').strip()
            if not re.fullmatch('[0-9a-fA-F]{2}', value):
                return None
            count += int(value.lower() == '06')
        return count
    except (OSError, UnicodeError):
        return None


def collect(osname, normal_authorized=False):
    if normal_authorized is not True:
        return result('not_requested', 'none')
    if osname == 'Darwin':
        # Only cached host registry metadata; no device opens.
        count = mac_count(run(['/usr/sbin/ioreg', '-a', '-r', '-c', 'IOUSBHostInterface'], 15))
        source = 'macos_host_registry'
    elif osname == 'Linux':
        count = linux_count()
        source = 'linux_sysfs'
    else:
        return result('unsupported', 'none')
    return result('host_metadata' if count is not None else 'unavailable', source, count)
