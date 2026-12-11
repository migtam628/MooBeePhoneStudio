"""Export read-only Windows Authenticode evidence as JSON, never install a package."""
import argparse
import json
from windows_support import inspect_signature


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package')
    parser.add_argument('--certificate-sha256')
    args = parser.parse_args()
    try:
        result = inspect_signature(args.package, args.certificate_sha256)
    except (OSError, ValueError, KeyError):
        parser.exit(2, 'Signature inspection unavailable; no trust decision made.\n')
    print(json.dumps(result, indent=2))
    return 0 if result['status'] == 'Valid' and result['reference_match'] is not False else 1


if __name__ == '__main__':
    raise SystemExit(main())
