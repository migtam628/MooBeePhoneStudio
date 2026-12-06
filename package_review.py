"""Read-only package digest comparison against an independent OEM reference.
Does not verify publisher identity, establish trust, or install anything.
"""
import argparse
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import stat

MAX_BYTES = 8 * 1024**3


def compare_package(path, expected_sha256):
    if not isinstance(expected_sha256, str) or not re.fullmatch(r'[0-9a-fA-F]{64}', expected_sha256.strip()):
        raise ValueError('An independent 64-digit SHA-256 reference is required')
    p = Path(path)
    if p.is_symlink() or not p.is_file():
        raise ValueError('Select a regular local package file')
    with p.open('rb') as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size > MAX_BYTES:
            raise ValueError('Unsupported package size or type')
        digest = hashlib.sha256()
        count = 0
        while chunk := stream.read(1024 * 1024):
            count += len(chunk)
            if count > MAX_BYTES:
                raise ValueError('Package too large')
            digest.update(chunk)
        after = os.fstat(stream.fileno())
        if count != before.st_size or (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (after.st_size, after.st_mtime_ns, after.st_ctime_ns):
            raise ValueError('Package changed while reading')
    value = digest.hexdigest()
    return {'sha256': value, 'bytes': count,
            'reference_match': hmac.compare_digest(value, expected_sha256.strip().lower()),
            'oem_identity_verified': False, 'installed': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('package', type=Path)
    p.add_argument('expected_sha256')
    args = p.parse_args()
    try:
        result = compare_package(args.package, args.expected_sha256)
    except (OSError, ValueError):
        print('Package review failed; no trust decision made.')
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result['reference_match'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
