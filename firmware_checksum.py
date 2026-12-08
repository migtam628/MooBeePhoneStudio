"""Offline SHA-256 comparison against an independently obtained reference; no device access."""
import argparse
import hashlib
import hmac
import json
import re
import sys
from pathlib import Path


def check(path, expected):
    if not isinstance(expected, str) or not re.fullmatch(r'[a-fA-F0-9]{64}', expected.strip()):
        raise ValueError('invalid_reference')
    path = Path(path)
    if not path.is_file():
        raise ValueError('not_regular_file')
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    actual = digest.hexdigest()
    return {'schema': 'moobee.firmware.checksum.v1', 'algorithm': 'sha256',
            'actual': actual, 'match': hmac.compare_digest(actual, expected.strip().lower()),
            'publisher_verified': False, 'installation_authorized': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file')
    parser.add_argument('--expected-sha256', required=True)
    args = parser.parse_args()
    try:
        report = check(args.file, args.expected_sha256)
    except (OSError, ValueError):
        print(json.dumps({'status': 'file_or_reference_invalid'}))
        return 2
    print(json.dumps(report, indent=2))
    return 0 if report['match'] else 1


if __name__ == '__main__':
    sys.exit(main())
