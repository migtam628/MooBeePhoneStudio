"""Offline APK manifest and signature evidence using technician-installed SDK tools.
No ADB, device commands, signing, installation, downloads or renderer execution.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

MAX_APK = 512 * 1024 * 1024
MAX_OUTPUT = 1024 * 1024
PACKAGE = re.compile(r'[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z0-9_]+)+')


def parse_badging(text):
    rows = [line for line in text.splitlines() if line.startswith('package: ')]
    if len(rows) != 1:
        raise ValueError('manifest package')
    m = re.match(r"package: name='([^']+)' versionCode='([0-9]{1,16})' versionName='([^']*)'", rows[0])
    if not m or not PACKAGE.fullmatch(m[1]) or len(m[1]) > 255 or len(m[3]) > 256 or not all(c.isprintable() for c in m[3]) or int(m[2]) > 9007199254740991:
        raise ValueError('manifest package')
    result = {'application_id': m[1], 'version_code': int(m[2]), 'version_name': m[3]}
    for label, key in [('sdkVersion', 'min_sdk'), ('targetSdkVersion', 'target_sdk')]:
        values = re.findall(r"^" + label + r":'([0-9]{1,4})'$", text, re.M)
        if len(values) == 1 and 0 < int(values[0]) <= 10000:
            result[key] = int(values[0])
    return result


def parse_signers(text):
    rows = re.findall(r'^Signer #([0-9]+) certificate SHA-256 digest: ([0-9a-fA-F]{64})\s*$', text, re.M)
    if not rows or len(rows) > 32 or len({i for i, _ in rows}) != len(rows) or len({d.lower() for _, d in rows}) != len(rows):
        raise ValueError('signer digest evidence missing or ambiguous')
    return sorted({digest.lower() for _, digest in rows})


def run_tool(args):
    env = dict(os.environ)
    for key in ('JAVA_TOOL_OPTIONS', '_JAVA_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH'):
        env.pop(key, None)
    with tempfile.TemporaryFile() as out:
        result = subprocess.run([str(x) for x in args], stdin=subprocess.DEVNULL,
                                stdout=out, stderr=subprocess.DEVNULL, timeout=90,
                                env=env, shell=False, check=False)
        if out.tell() > MAX_OUTPUT:
            raise ValueError('SDK output too large')
        out.seek(0)
        return result.returncode, out.read(MAX_OUTPUT+1).decode('utf-8', errors='strict')


def checked_file(path):
    path = Path(path).expanduser()
    if not path.is_absolute() or not path.is_file():
        raise ValueError('absolute existing file required')
    return path.resolve(strict=True)


def review(apk, tools, java, expected_signer=None, runner=run_tool):
    if expected_signer is not None and not re.fullmatch(r'[0-9a-fA-F]{64}', expected_signer):
        raise ValueError('expected signer must be SHA-256 hex')
    source = checked_file(apk)
    if source.suffix.lower() != '.apk' or not 0 < source.stat().st_size <= MAX_APK:
        raise ValueError('APK must be nonempty and at most 512 MiB')
    tools = Path(tools).expanduser()
    if not tools.is_absolute() or not tools.is_dir():
        raise ValueError('absolute SDK build-tools directory required')
    tools = tools.resolve(strict=True)
    aapt = checked_file(tools / ('aapt2.exe' if os.name == 'nt' else 'aapt2'))
    jar = checked_file(tools / 'lib/apksigner.jar')
    java = checked_file(java)
    if not aapt.is_relative_to(tools) or not jar.is_relative_to(tools):
        raise ValueError('SDK tool escaped selected directory')
    # Both tools see the exact same private copy; no extraction or execution of APK code.
    with tempfile.TemporaryDirectory(prefix='moobee-apk-') as tmp:
        snapshot = Path(tmp) / 'input.apk'
        digest = hashlib.sha256(); size = 0
        with source.open('rb') as src, snapshot.open('xb') as dst:
            while chunk := src.read(1024*1024):
                size += len(chunk)
                if size > MAX_APK: raise ValueError('APK exceeds limit')
                digest.update(chunk); dst.write(chunk)
        if not size: raise ValueError('empty APK')
        report = {'schema':'moobee.apk.sdk.v1','sha256':digest.hexdigest(),'bytes':size,
                  'signature':'not_verified','manifest':None,'signer_sha256':[],
                  'reference_match':None,'publisher_authenticated':False,'device_modified':False}
        code, text = runner([aapt, 'dump', 'badging', snapshot])
        if code == 0:
            report['manifest'] = parse_badging(text)
        code, text = runner([java, '-jar', jar, 'verify', '--verbose', '--print-certs', snapshot])
        if code == 0:
            report['signer_sha256'] = parse_signers(text)
            report['signature'] = 'verified_by_sdk'
            if expected_signer is not None:
                # A single expected signer is not enough to authenticate a multi-signer APK.
                report['reference_match'] = report['signer_sha256'] == [expected_signer.lower()]
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('apk', type=Path)
    parser.add_argument('--build-tools', type=Path, required=True, help='Trusted installed Android SDK build-tools directory')
    parser.add_argument('--java', type=Path, required=True, help='Trusted absolute Java executable')
    parser.add_argument('--expected-signer', help='Independently obtained single signer SHA-256')
    args = parser.parse_args()
    try:
        report = review(args.apk, args.build_tools, args.java, args.expected_signer)
    except (OSError, ValueError, subprocess.SubprocessError):
        parser.exit(2, 'APK SDK review unavailable or invalid input\n')
    print(json.dumps(report, ensure_ascii=True))
    return 0 if report['signature'] == 'verified_by_sdk' and report['manifest'] is not None and report['reference_match'] is not False else 1


if __name__ == '__main__':
    raise SystemExit(main())
