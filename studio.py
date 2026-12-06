"""Read-only presentation and privacy-minimal technician history."""
import datetime
import json
import os
from pathlib import Path
import sqlite3
import uuid

STATES = ('device', 'unauthorized', 'offline', 'recovery', 'sideload', 'bootloader', 'no permissions')
SCAN_STATES = ('ok', 'missing', 'unavailable', 'unsupported')


def inventory(result):
    """Unify presentation, not physical identity: no speculative USB/ADB joins."""
    rows = []
    for item in result['usb']:
        rows.append(('USB', item.get('descriptor_vendor') or item.get('manufacturer', 'unknown'),
                     item['vid'] + ':' + item['pid'], item.get('driver_health', 'unknown'),
                     'descriptor' if item.get('descriptor_vendor') else 'vendor_id'))
    for item in result['adb']:
        rows.append(('ADB', item.get('manufacturer', 'unknown'), item.get('model') or 'unknown',
                     item['state'], 'adb'))
    return rows


def summary(result):
    """Never persist raw descriptors, device identifiers, models or account details."""
    return {
        'usb_count': len(result['usb']), 'adb_count': len(result['adb']),
        'usb_status': result['usb_status'] if result['usb_status'] in SCAN_STATES else 'unavailable',
        'adb_status': result['adb_status'] if result['adb_status'] in SCAN_STATES else 'unavailable',
        'states': sorted({x['state'] for x in result['adb'] if x.get('state') in STATES}),
    }


class History:
    def __init__(self, directory=None, session_only=False, *, windows_acl_lab=False):
        if windows_acl_lab and (os.name != 'nt' or directory is None or session_only):
            raise ValueError('Windows ACL lab requires explicit Windows directory')
        self.windows_acl_lab = windows_acl_lab
        self.session_only = session_only or (os.name == 'nt' and not windows_acl_lab)
        self.anchor = None
        self.uri = 'file:mps-' + uuid.uuid4().hex + '?mode=memory&cache=shared'
        self.directory = Path(directory) if directory is not None else Path.home() / '.moobee-phone-studio'

    def _connect(self):
        if self.session_only:
            if self.anchor is None:
                self.anchor = sqlite3.connect(self.uri, uri=True)
            conn = sqlite3.connect(self.uri, uri=True)
            conn.execute("PRAGMA temp_store=MEMORY")
            conn.execute('CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY, utc TEXT NOT NULL, summary TEXT NOT NULL)')
            return conn
        if self.windows_acl_lab:
            from windows_acl import prepare_private_directory
            prepare_private_directory(self.directory)
            path = self.directory / 'history.sqlite3'
            if not path.exists():
                fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                os.close(fd)
            prepare_private_directory(self.directory)
            conn = sqlite3.connect(path, timeout=3)
            try:
                conn.execute('PRAGMA temp_store=MEMORY')
                conn.execute('CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY, utc TEXT NOT NULL, summary TEXT NOT NULL)')
            except Exception:
                conn.close()
                raise
            return conn
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self.directory.is_symlink() or not self.directory.is_dir():
            raise OSError('Invalid history directory')
        if os.name != 'nt' and (self.directory.stat().st_uid != os.getuid() or self.directory.stat().st_mode & 0o077):
            raise PermissionError('History directory must be private')
        path = self.directory / 'history.sqlite3'
        if path.is_symlink():
            raise OSError('Invalid history file')
        if not path.exists():
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(fd)
        if os.name != 'nt' and (path.stat().st_uid != os.getuid() or path.stat().st_mode & 0o077):
            raise PermissionError('History file must be private')
        conn = sqlite3.connect(path, timeout=3)
        conn.execute('CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY, utc TEXT NOT NULL, summary TEXT NOT NULL)')
        return conn

    def close(self):
        if self.anchor is not None:
            self.anchor.close()
            self.anchor = None

    def save(self, result, authorized):
        if not authorized:
            raise PermissionError('Owner authorization required')
        now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
        conn = self._connect()
        try:
            with conn:
                conn.execute('INSERT INTO history (utc,summary) VALUES (?,?)', (now, json.dumps(summary(result))))
                conn.execute('DELETE FROM history WHERE id NOT IN (SELECT id FROM history ORDER BY id DESC LIMIT 100)')
        finally:
            conn.close()

    def recent(self):
        conn = self._connect()
        try:
            return [(utc, json.loads(payload)) for utc, payload in conn.execute('SELECT utc, summary FROM history ORDER BY id DESC LIMIT 100')]
        finally:
            conn.close()

    def clear(self):
        conn = self._connect()
        try:
            with conn:
                conn.execute('DELETE FROM history')
        finally:
            conn.close()
