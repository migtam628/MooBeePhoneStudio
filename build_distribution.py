"""Build native installer candidates for the current OS only."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

from distribution_validation import installer_paths, verify_installer, write_checksums, seal_macos_runtime, verify_macos_signature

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
    # Tauri may remove the intermediate .app after building the DMG.
    # Validate the actual installer(s); verify_installer mounts/extracts them.
    paths = installer_paths(bundle, platform, ARTIFACTS)
    for path in paths:
        print('Installer candidate:', path, path.stat().st_size, 'bytes')
    return paths


def signing_identity(platform, release, profile, env):
    if platform != 'darwin':
        if release or profile:
            raise RuntimeError('macOS signing options require macOS')
        return None
    if release:
        identity = env.get('APPLE_SIGNING_IDENTITY', '')
        if not identity.startswith('Developer ID Application:') or not profile:
            raise RuntimeError('Developer ID identity and --notary-profile required')
        return identity
    if profile:
        raise RuntimeError('--notary-profile requires --macos-release')
    return '-'


def recover_generated(path):
    # Preserve rather than recursively delete failed output; never follow links.
    if path.is_symlink() or any(parent.is_symlink() for parent in path.parents):
        raise RuntimeError('Unsafe generated path / Ruta no segura')
    if path.exists():
        if not path.is_dir():
            raise RuntimeError('Expected generated directory')
        dest = path.with_name(path.name + '.previous-' + str(time.time_ns()))
        if dest.exists() or dest.is_symlink():
            raise RuntimeError('Recovery destination already exists')
        path.rename(dest)
        print('Preserved / Conservado:', dest, flush=True)


def create_macos_dmg(bundle, stage, identity, version):
    """Tauri resource copying may materialize symlinks. Restore the exact
    generated onedir tree before signing, then create a DMG from that app.
    Only generated build output is replaced, never an installed application.
    """
    app = bundle / 'macos' / 'MooBeePhoneStudio.app'
    if not app.is_dir() or app.is_symlink():
        raise RuntimeError('Missing generated macOS app')
    runtime = app / 'Contents/Resources/runtime/worker'
    if any(p.is_symlink() for p in (runtime, *runtime.parents)):
        raise RuntimeError('Unexpected generated runtime symlink')
    if runtime.exists():
        shutil.rmtree(runtime)
    shutil.copytree(stage, runtime, symlinks=True)
    worker = runtime / 'moobee-worker'
    seal_macos_runtime(app, worker, identity)
    # Verify before packaging. Release Gatekeeper acceptance occurs after notarization.
    verify_macos_signature(app, worker)
    smoke_worker(worker)
    dmg_dir = bundle / 'dmg'
    dmg_dir.mkdir(exist_ok=False)
    dmg = dmg_dir / f'MooBeePhoneStudio_{version}_aarch64.dmg'
    with tempfile.TemporaryDirectory(prefix='moobee-dmg-') as tmp:
        root = Path(tmp)
        shutil.copytree(app, root / app.name, symlinks=True)
        (root / 'Applications').symlink_to('/Applications', target_is_directory=True)
        subprocess.run(['/usr/bin/hdiutil', 'create', '-volname', 'MooBeePhoneStudio',
                        '-srcfolder', str(root), '-format', 'UDZO', str(dmg)], check=True, timeout=600)
    return dmg


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker-only', action='store_true')
    parser.add_argument('--repair', action='store_true', help='Explicit npm dependency repair')
    parser.add_argument('--recover', action='store_true', help='Move existing generated output aside')
    parser.add_argument('--macos-release', action='store_true', help='Require Developer ID and notarized DMG')
    parser.add_argument('--notary-profile', help='Existing notarytool keychain profile (not a secret)')
    args = parser.parse_args(argv)
    if sys.platform not in TARGETS:
        parser.error('Unsupported packaging platform')
    if sys.version_info < (3, 12):
        parser.error('Python 3.12+ required / Se requiere Python 3.12+')
    if args.worker_only and (args.macos_release or args.notary_profile):
        parser.error('Release signing requires full distribution')
    identity = signing_identity(sys.platform, args.macos_release, args.notary_profile, os.environ)
    import launch
    npm = None if args.worker_only else launch.preflight(NATIVE, repair=args.repair)
    if args.recover:
        recover_generated(TAURI/'runtime'/'worker')
        if not args.worker_only:
            recover_generated(TAURI/'target'/'release'/'bundle')
    stage = TAURI/'runtime'/'worker'
    bundle = TAURI/'target'/'release'/'bundle'
    generated = [stage] if args.worker_only else [stage, bundle]
    for path in generated:
        if path.is_symlink() or any(parent.is_symlink() for parent in path.parents):
            raise RuntimeError('Unsafe generated path / Ruta no segura')
        if path.exists():
            raise RuntimeError('Generated output already exists; use --recover / Use --recover: ' + str(path))
    with tempfile.TemporaryDirectory(prefix='moobee-package-') as tmp:
        tmp = Path(tmp)
        subprocess.run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onedir',
                        '--name', 'moobee-worker', '--distpath', str(tmp/'dist'), '--workpath', str(tmp/'work'),
                        '--specpath', str(tmp), '--paths', str(ROOT),
                        *(['--codesign-identity', identity] if identity and identity != '-' else []), str(ROOT/'packaged_worker.py')], check=True)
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
        env = {**os.environ, 'CARGO_TARGET_DIR': str(TAURI/'target')}
        if identity:
            # Use the installed keychain identity; never import credentials implicitly.
            for key in ('APPLE_CERTIFICATE','APPLE_CERTIFICATE_PASSWORD','APPLE_ID','APPLE_PASSWORD',
                        'APPLE_TEAM_ID','APPLE_API_KEY','APPLE_API_ISSUER','APPLE_API_KEY_PATH'):
                env.pop(key, None)
            env['APPLE_SIGNING_IDENTITY'] = identity
        subprocess.run([npm, 'run', 'tauri', '--', 'build', '--config', 'src-tauri/tauri.distribution.conf.json',
                        '--features', 'bundled-worker', '--bundles', 'app' if sys.platform == 'darwin' else TARGETS[sys.platform]], cwd=NATIVE, env=env, check=True)
        bundle = TAURI/'target'/'release'/'bundle'
        if sys.platform == 'darwin':
            version = json.loads((TAURI/'tauri.conf.json').read_text())['version']
            create_macos_dmg(bundle, stage, identity, version)
        paths = verify_bundles(bundle, sys.platform)
        for path in paths:
            if args.macos_release:
                subprocess.run(['/usr/bin/xcrun', 'notarytool', 'submit', str(path), '--keychain-profile',
                                args.notary_profile, '--wait'], check=True, timeout=1800)
                subprocess.run(['/usr/bin/xcrun', 'stapler', 'staple', str(path)], check=True, timeout=180)
                subprocess.run(['/usr/bin/xcrun', 'stapler', 'validate', str(path)], check=True, timeout=180)
            verify_installer(path, sys.platform, smoke_worker, release=args.macos_release)
        write_checksums(bundle, paths)
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (RuntimeError, OSError, subprocess.SubprocessError) as error:
        print('Packaging failed / Falló empaquetado:', type(error).__name__, file=sys.stderr)
        # Avoid printing commands containing signing configuration or credentials.
        if isinstance(error, RuntimeError):
            print(error, file=sys.stderr)
        raise SystemExit(1)
