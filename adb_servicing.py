"""Fixed source-only ADB servicing operations for normal, owner-authorized USB use.
No lock/setup screens, shell prompt, arbitrary scripts, security settings or app writes.
"""
import argparse
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import threading
import zlib

from android_service import selected_usb
from packaged_worker import resolve_adb

OPERATIONS = ('connection-check', 'server-start', 'app-inventory', 'screenshot', 'screen-record', 'export-download', 'normal-reboot')
CONFIRM = {'server-start', 'screenshot', 'screen-record', 'export-download', 'normal-reboot'}
TEXT_LIMIT = 512 * 1024
PNG_LIMIT = 16 * 1024 * 1024
FILE_LIMIT = 32 * 1024 * 1024
VIDEO_LIMIT = 32 * 1024 * 1024
BASENAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}')


def local_env():
    env = dict(os.environ)
    for key in ('ADB_SERVER_SOCKET', 'ADB_SERVER_PORT', 'ANDROID_ADB_SERVER_ADDRESS',
                'ANDROID_ADB_SERVER_PORT', 'ANDROID_SERIAL'):
        env.pop(key, None)
    return env


def run(adb, args, limit=TEXT_LIMIT, timeout=15):
    """Read at most limit+1 bytes, terminate on overflow or timeout. Never use a host shell."""
    data = bytearray()
    errors = []
    child = subprocess.Popen([adb, *args], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, env=local_env(), shell=False)
    def read():
        try:
            with child.stdout as stream:
                while chunk := stream.read(min(65536, limit+1-len(data))):
                    data.extend(chunk)
                    if len(data) > limit:
                        errors.append('output_limit')
                        try: child.kill()
                        except OSError: pass
                        return
        except (OSError, ValueError):
            errors.append('output_error')
    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    try:
        code = child.wait(timeout=timeout)
    except (subprocess.TimeoutExpired, KeyboardInterrupt):
        try: child.kill()
        except OSError: pass
        child.wait(timeout=5)
        raise
    finally:
        # A descendant retaining stdout must not block the calling thread.
        reader.join(timeout=2)
    if reader.is_alive() or errors or code != 0:
        raise ValueError(errors[0] if errors else 'command_failed')
    return bytes(data)


def transport(raw):
    text = raw.decode('utf-8', 'strict')
    serial = selected_usb(text)
    if not serial:
        raise ValueError('single_authorized_usb_required')
    row = next(line.split() for line in text.splitlines() if line.split() and line.split()[0] == serial)
    ids = [x.removeprefix('transport_id:') for x in row[2:] if x.startswith('transport_id:')]
    if len(ids) != 1 or not re.fullmatch(r'[1-9][0-9]{0,9}', ids[0]) or int(ids[0]) > 2147483647:
        raise ValueError('usb_transport_unavailable')
    return serial, ids[0]


def png_valid(data):
    if not data.startswith(b'\x89PNG\r\n\x1a\n') or len(data) > PNG_LIMIT:
        return False
    offset, first, idat = 8, True, False
    while offset+12 <= len(data):
        n = int.from_bytes(data[offset:offset+4], 'big')
        kind = data[offset+4:offset+8]; end = offset+12+n
        if end > len(data): return False
        chunk = data[offset+8:offset+8+n]
        if zlib.crc32(kind+chunk) != int.from_bytes(data[end-4:end], 'big'): return False
        if first:
            if kind != b'IHDR' or n != 13: return False
            w,h = struct.unpack('>II',chunk[:8])
            if not 0 < w <= 16384 or not 0 < h <= 16384 or w*h > 64_000_000: return False
            first = False
        elif kind == b'IHDR': return False
        if kind == b'IDAT': idat = True
        if kind == b'IEND': return n == 0 and idat and end == len(data)
        offset = end
    return False


def annex_b_header(data):
    # Minimal format check, not a decoder or a guarantee of playable/visible content.
    if not 5 <= len(data) <= VIDEO_LIMIT or not data.startswith((b'\x00\x00\x01',b'\x00\x00\x00\x01')):
        return False
    units = re.split(b'\x00\x00\x00?\x01',data)
    kinds = {u[0] & 31 for u in units if u and not (u[0] & 0x80)}
    return {7,8}.issubset(kinds) and bool(kinds & {1,5})


def save_new(path, data):
    path = Path(path).expanduser()
    if not path.is_absolute() or not path.parent.is_dir():
        raise ValueError('absolute_output_existing_parent_required')
    # Exclusive creation rejects existing files and symlinks, never overwrites.
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os,'O_BINARY',0), 0o600), 'wb') as f:
        f.write(data)


def perform(adb, operation, authorized=False, confirmed=False, output=None, filename=None, runner=run):
    if operation not in OPERATIONS or authorized is not True:
        raise ValueError('normal_unlocked_authorization_required')
    if operation in CONFIRM and confirmed is not True:
        raise ValueError('explicit_operation_confirmation_required')
    if not adb or not Path(adb).is_absolute():
        raise ValueError('official_adb_unavailable')
    needs_output = operation in ('screenshot', 'screen-record', 'export-download')
    if needs_output != (output is not None) or (operation == 'export-download') != (filename is not None):
        raise ValueError('operation_arguments')
    if output is not None:
        out = Path(output).expanduser()
        if not out.is_absolute() or not out.parent.is_dir() or out.exists() or out.is_symlink():
            raise ValueError('new_absolute_output_required')
        if operation == 'screenshot' and out.suffix.lower() != '.png':
            raise ValueError('png_output_required')
        if operation == 'screen-record' and out.suffix.lower() != '.h264':
            raise ValueError('h264_output_required')
    if filename is not None and (not BASENAME.fullmatch(filename) or filename in ('.','..')):
        raise ValueError('download_basename_required')
    report = {'schema':'moobee.adb.servicing.v1','operation':operation,
              'authorization_attested':True,'status':'ok','frp_status':'not_determined'}
    if operation == 'server-start':
        runner(adb, ('start-server',), TEXT_LIMIT, 15)
        report['status'] = 'host_start_requested'
        return report
    def current():
        return transport(runner(adb, ('devices','-l'), TEXT_LIMIT, 15))
    target = current()
    def pinned(*args, limit=TEXT_LIMIT, timeout=15, after=True):
        if current() != target: raise ValueError('device_changed')
        data = runner(adb, ('-t',target[1],*args), limit, timeout)
        if after and current() != target: raise ValueError('device_changed')
        return data
    if operation == 'connection-check':
        report['status'] = 'single_authorized_usb_observed'
    elif operation == 'app-inventory':
        from android_service import PACKAGE, parse_app_versions
        text = pinned('shell','pm','list','packages','-3').decode('utf-8','strict')
        lines = [x for x in text.splitlines() if x.strip()]
        apps = [x.removeprefix('package:') for x in lines]
        if len(apps)>2000 or len(set(apps))!=len(apps) or any(not line.startswith('package:') or len(app)>255 or not PACKAGE.fullmatch(app) for line,app in zip(lines,apps)):
            raise ValueError('invalid_inventory')
        report['apps'] = sorted(apps)
        try:
            raw = pinned('shell','pm','list','packages','-3','--show-versioncode').decode('utf-8','strict')
            report['app_versions'] = parse_app_versions(raw,apps)
        except (ValueError, OSError, UnicodeError):
            # Preserve only if the same transport is still present.
            if current()!=target: raise ValueError('device_changed')
            report['app_versions'] = None
    elif operation == 'screenshot':
        data = pinned('exec-out','screencap','-p',limit=PNG_LIMIT,timeout=20)
        if not png_valid(data): raise ValueError('invalid_or_unavailable_png')
        save_new(output,data); report['bytes'] = len(data)
    elif operation == 'screen-record':
        # Standard Android screen recorder; fixed short duration, no security overrides.
        data = pinned('exec-out','screenrecord','--output-format=h264','--time-limit','10','-',limit=VIDEO_LIMIT,timeout=25)
        if not annex_b_header(data): raise ValueError('recording_unavailable_or_invalid')
        save_new(output,data); report['bytes'] = len(data)
        report['status'] = 'recording_saved_unverified_playback'
    elif operation == 'export-download':
        # Only a user-selected ordinary file in primary shared Download storage.
        # Never browse private app directories, follow a different canonical path or accept a shell fragment.
        path = '/storage/emulated/0/Download/' + filename
        def check_file():
            canonical = pinned('shell','realpath',path).decode('utf-8','strict').strip()
            if canonical != path: raise ValueError('noncanonical_download_file')
            pinned('shell','test','-f',path)
            size = pinned('shell','stat','-c','%s',path).decode('ascii','strict').strip()
            if not re.fullmatch(r'[0-9]{1,10}',size) or int(size)>FILE_LIMIT: raise ValueError('download_size_limit')
            return int(size)
        size = check_file()
        data = pinned('exec-out','cat',path,limit=FILE_LIMIT,timeout=30)
        if len(data)!=size or check_file()!=size: raise ValueError('file_changed')
        save_new(output,data); report['bytes'] = len(data)
    elif operation == 'normal-reboot':
        pinned('reboot',after=False)
        report['status'] = 'reboot_requested_not_verified'
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('operation', choices=OPERATIONS)
    parser.add_argument('--authorized-unlocked',action='store_true',help='Owner present/consenting, normal unlocked home screen, existing USB debugging approval; never setup or verification screen')
    parser.add_argument('--confirm',action='store_true',help='Explicitly approve this operation and its impact')
    parser.add_argument('--output',type=Path)
    parser.add_argument('--filename',help='Exact simple filename in primary shared Download only')
    args = parser.parse_args(argv)
    if not args.authorized_unlocked:
        parser.error('Normal unlocked owner authorization is required / Se requiere autorización del propietario con pantalla desbloqueada')
    try:
        report = perform(resolve_adb(),args.operation,args.authorized_unlocked,args.confirm,args.output,args.filename)
    except (OSError,ValueError,UnicodeError,subprocess.SubprocessError):
        print(json.dumps({'schema':'moobee.adb.servicing.v1','operation':args.operation,'status':'rejected_or_failed','frp_status':'not_determined'}))
        return 1
    print(json.dumps(report,ensure_ascii=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
