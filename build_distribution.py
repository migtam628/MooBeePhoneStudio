"""Build unsigned native installer candidates for the current OS only."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from distribution_validation import installer_paths, verify_installer, write_checksums

ROOT = Path(__file__).resolve().parent
NATIVE = ROOT / 'native'
TAURI = NATIVE / 'src-tauri'
TARGETS = {'darwin': 'dmg', 'win32': 'msi,nsis', 'linux': 'appimage,deb'}
ARTIFACTS = {'darwin': ('dmg/*.dmg',), 'win32': ('msi/*.msi', 'nsis/*.exe'), 'linux': ('appimage/*.AppImage', 'deb/*.deb')}


def worker_name(platform):
    return 'moobee-worker.exe' if platform == 'win32' else 'moobee-worker'


def smoke_worker(executable):
    # A clean, empty PATH prevents ADB or real-device access during acceptance.
    env = {**os.environ, 'PATH': ''}
    for key in ('PYTHONPATH', 'PYTHONHOME'):
        env.pop(key, None)
    rejected = subprocess.run([str(executable)], input='', text=True, capture_output=True, env=env, timeout=30)
    if rejected.returncode != 2 or rejected.stdout.strip():
        raise RuntimeError('Worker authorization check failed')
    with subprocess.Popen([str(executable), '--authorized-unlocked'], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env) as child:
        # Do not close the control pipe: EOF requests cancellation.
        try:
            child.wait(timeout=30)
        except subprocess.TimeoutExpired:
            child.kill(); child.wait(); raise
        report = json.loads(child.stdout.read())
        if child.returncode or report.get('status') != 'adb_not_installed' or report.get('device_modified') is not False or report.get('frp_status') != 'not_determined':
            raise RuntimeError('Worker smoke test failed')


def verify_bundles(bundle, platform):
    for pattern in ARTIFACTS[platform]:
        paths = [p for p in bundle.glob(pattern) if p.is_file() and p.stat().st_size > 0]
        if not paths:
            raise RuntimeError('Expected installer not created: ' + pattern)
        for path in paths:
            print('Installer candidate:', path, path.stat().st_size, 'bytes')
    if platform == 'darwin':
        apps = list((bundle/'macos').glob('*.app'))
        if len(apps) != 1:
            raise RuntimeError('Expected exactly one macOS application bundle')
        worker = apps[0]/'Contents'/'Resources'/'runtime'/'worker'/worker_name(platform)
        smoke_worker(worker)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker-only', action='store_true')
    args = parser.parse_args(argv)
    if sys.platform not in TARGETS:
        parser.error('Unsupported packaging platform')
    import launch
    if not args.worker_only and (TAURI/'target'/'release'/'bundle').exists():
        raise RuntimeError('Remove previous generated target/release/bundle directory first')
    with tempfile.TemporaryDirectory(prefix='moobee-package-') as tmp:
        tmp = Path(tmp)
        subprocess.run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onedir',
                        '--name', 'moobee-worker', '--distpath', str(tmp/'dist'), '--workpath', str(tmp/'work'),
                        '--specpath', str(tmp), '--paths', str(ROOT), str(ROOT/'packaged_worker.py')], check=True)
        built = tmp/'dist'/'moobee-worker'
        smoke_worker(built/worker_name(sys.platform))
        stage = TAURI/'runtime'/'worker'
        # Never overwrite an existing directory or follow a user-controlled link.
        stage.parent.mkdir(exist_ok=True)
        if stage.parent.is_symlink() or stage.exists() or stage.is_symlink():
            raise RuntimeError('Remove previous generated runtime/worker directory first')
        shutil.copytree(built, stage, symlinks=True)
        smoke_worker(stage/worker_name(sys.platform))
        if args.worker_only:
            print('Packaged worker smoke test passed:', stage)
            return 0
        npm = launch.preflight(NATIVE)
        env = {**os.environ, 'CARGO_TARGET_DIR': str(TAURI/'target')}
        subprocess.run([npm, 'run', 'tauri', '--', 'build', '--config', 'src-tauri/tauri.distribution.conf.json',
                        '--features', 'bundled-worker', '--bundles', TARGETS[sys.platform]], cwd=NATIVE, env=env, check=True)
        bundle = TAURI/'target'/'release'/'bundle'
        verify_bundles(bundle, sys.platform)
        paths = installer_paths(bundle, sys.platform, ARTIFACTS)
        for path in paths:
            verify_installer(path, sys.platform, smoke_worker)
        write_checksums(bundle, paths)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
