"""Windows notification and offline signature inspection; never installs software."""
import ctypes as c
import json
import hmac
import re
import os
from pathlib import Path
import subprocess
import threading
import uuid

# Keep callback references alive if unregister fails; never free a live callback.
_retained = []


class WindowsHotplug:
    def __init__(self):
        self.handle = c.c_void_p()
        self.lock = threading.Lock()
        self.changed = False
        self.active = False
        if os.name != 'nt':
            return
        try:
            class Filter(c.Structure):
                _fields_ = [('size', c.c_uint32), ('flags', c.c_uint32),
                            ('kind', c.c_uint32), ('reserved', c.c_uint32),
                            ('data', c.c_uint16 * 200)]
            f = Filter()
            f.size = c.sizeof(f)
            guid = uuid.UUID('a5dcbf10-6530-11d2-901f-00c04fb951ed')
            c.memmove(c.addressof(f.data), guid.bytes_le, 16)
            callback = c.WINFUNCTYPE(c.c_uint32, c.c_void_p, c.c_void_p,
                                     c.c_uint32, c.c_void_p, c.c_uint32)
            self.callback = callback(self.notify)
            dll = c.WinDLL('cfgmgr32.dll', winmode=0x800)
            self.unregister = dll.CM_Unregister_Notification
            self.unregister.argtypes = [c.c_void_p]
            self.unregister.restype = c.c_uint32
            register = dll.CM_Register_Notification
            register.argtypes = [c.POINTER(Filter), c.c_void_p, callback, c.POINTER(c.c_void_p)]
            register.restype = c.c_uint32
            self.active = register(c.byref(f), None, self.callback, c.byref(self.handle)) == 0
        except (OSError, AttributeError):
            self.active = False

    @property
    def available(self):
        return self.active

    def notify(self, handle, context, action, data, size):
        # Only arrival/removal; do not read or retain the event payload.
        if action in (0, 1):
            with self.lock:
                self.changed = True
        return 0

    def drain(self):
        with self.lock:
            changed, self.changed = self.changed, False
        return self.active and changed

    def close(self):
        if self.active:
            self.active = False
            if self.unregister(self.handle) != 0:
                _retained.append(self)


def inspect_signature(path, expected_certificate_sha256=None):
    """Report Windows trust status; never execute a package or assert OEM identity."""
    if expected_certificate_sha256 is not None:
        expected_certificate_sha256 = expected_certificate_sha256.strip().lower()
        if not re.fullmatch(r'[0-9a-f]{64}', expected_certificate_sha256):
            raise ValueError('Expected SHA-256 certificate fingerprint (64 hex characters)')
    if os.name != 'nt':
        raise OSError('Windows signature inspection only')
    p = Path(path).resolve(strict=True)
    if not p.is_file() or p.suffix.lower() not in ('.exe', '.msi', '.cat'):
        raise ValueError('Select a local EXE, MSI or CAT package')
    exe = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    script = "$ErrorActionPreference='Stop'; $s=Get-AuthenticodeSignature -LiteralPath $env:MPS_SIGNATURE_FILE; $fingerprint=$null; if ($null -ne $s.SignerCertificate) { $sha=[Security.Cryptography.SHA256]::Create(); try { $fingerprint=[BitConverter]::ToString($sha.ComputeHash($s.SignerCertificate.RawData)).Replace('-','').ToLowerInvariant() } finally { $sha.Dispose() } }; [pscustomobject]@{status=$s.Status.ToString(); signer=$s.SignerCertificate.Subject; certificate_sha256=$fingerprint} | ConvertTo-Json -Compress"
    try:
        result = subprocess.run([str(exe), '-NoProfile', '-NonInteractive', '-Command', script],
                                env={**os.environ, 'MPS_SIGNATURE_FILE': str(p)},
                                capture_output=True, timeout=30, check=True, text=True)
        data = json.loads(result.stdout)
        if not isinstance(data, dict):
            raise ValueError('Invalid signature result')
    except (OSError, subprocess.SubprocessError, ValueError):
        return {'status': 'Unverified', 'signer': None,
                'certificate_sha256': None, 'reference_match': False if expected_certificate_sha256 else None,
                'oem_identity_verified': False, 'installed': False}
    status = data.get('status')
    if status not in ('Valid','UnknownError','NotSigned','HashMismatch','NotTrusted','NotSupportedFileFormat','Incompatible'):
        status = 'Unverified'
    signer = data.get('signer') if status != 'Unverified' else None
    fingerprint = data.get('certificate_sha256')
    fingerprint = fingerprint.lower() if status == 'Valid' and isinstance(fingerprint,str) and re.fullmatch(r'[0-9a-fA-F]{64}',fingerprint) else None
    match = None if expected_certificate_sha256 is None else bool(fingerprint and hmac.compare_digest(fingerprint, expected_certificate_sha256))
    return {'status': status, 'signer': signer[:512] if isinstance(signer, str) else None,
            'certificate_sha256': fingerprint, 'reference_match': match,
            'oem_identity_verified': False, 'installed': False}
