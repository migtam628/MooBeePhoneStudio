"""Launch the primary native workspace, or explicitly select legacy diagnostics."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys


def command(root, legacy=False):
    if legacy:
        return [sys.executable, str(root / 'app.py')], root
    native = root / 'native'
    npm = shutil.which('npm.cmd' if sys.platform == 'win32' else 'npm')
    if not npm or not (native / 'node_modules' / '@tauri-apps' / 'cli').is_dir():
        raise RuntimeError('Install native prerequisites, then run npm install inside native/. No automatic fallback to the legacy GUI.')
    return [npm, 'run', 'tauri', '--', 'dev'], native


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--legacy', action='store_true', help='Open the older Python diagnostic utility explicitly')
    args = parser.parse_args()
    try:
        cmd, cwd = command(Path(__file__).resolve().parent, args.legacy)
        return subprocess.call(cmd, cwd=cwd)
    except (RuntimeError, OSError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
