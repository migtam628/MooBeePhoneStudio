"""Inspect and smoke-test our own newly built installer candidates, never arbitrary archives."""
import hashlib
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import tempfile


def installer_paths(bundle, platform, patterns):
    result = []
    for pattern in patterns[platform]:
        paths = sorted(p for p in bundle.glob(pattern) if p.is_file() and not p.is_symlink() and p.stat().st_size)
        if len(paths) != 1:
            raise RuntimeError('Expected exactly one installer: ' + pattern)
        result.extend(paths)
    return result


def run(args, **kwargs):
    subprocess.run([str(x) for x in args], check=True, timeout=180, **kwargs)


def native_signature_target(path):
    """Verify a framework's main binary in its versioned bundle context.

    Other Mach-O files (including helpers inside a framework) still get their
    own verification. Never treat a failed verification as a success.
    """
    for framework in path.parents:
        if framework.suffix != '.framework':
            continue
        relative = path.relative_to(framework).parts
        if (len(relative) == 3 and relative[0] == 'Versions'
                and relative[1] != 'Current' and relative[2] == framework.stem):
            return framework, relative[1]
        if relative == (framework.stem,):
            return framework, None
    return path, None


def runtime_signature_targets(bundle, worker):
    """Enumerate fixed bundled Mach-O targets; preserve framework context."""
    bundle, worker = bundle.resolve(strict=True), worker.resolve(strict=True)
    magic = {bytes.fromhex(x) for x in ('feedface','cefaedfe','feedfacf','cffaedfe',
                                        'cafebabe','bebafeca','cafebabf','bfbafeca')}
    checked = set()
    for path in sorted(worker.parent.rglob('*')):
        if path.is_symlink():
            if not path.resolve(strict=True).is_relative_to(bundle):
                raise RuntimeError('Runtime link escaped app bundle')
            continue
        if not path.is_file():
            continue
        with path.open('rb') as f:
            native = f.read(4) in magic
        if native or path == worker:
            target, version = native_signature_target(path.resolve(strict=True))
            if not target.is_relative_to(bundle):
                raise RuntimeError('Runtime signature target escaped app bundle')
            checked.add((target, version))
    # Nested libraries before their enclosing frameworks; main app is last.
    return sorted(checked, key=lambda item: (-len(item[0].parts), str(item[0]), item[1] or ''))


def seal_macos_runtime(bundle, worker, identity):
    """Sign our generated runtime from the inside out; never suppress failures."""
    options = ['--timestamp=none'] if identity == '-' else ['--timestamp', '--options', 'runtime']
    for target, version in runtime_signature_targets(bundle, worker):
        args = ['/usr/bin/codesign', '--force', '--sign', identity, *options]
        if version is not None:
            args.append('--bundle-version=' + version)
        run([*args, target])
    run(['/usr/bin/codesign', '--force', '--sign', identity, *options, bundle])


def verify_macos_signature(bundle, worker, *, release=False):
    bundle, worker = bundle.resolve(strict=True), worker.resolve(strict=True)
    seal = bundle / 'Contents' / '_CodeSignature' / 'CodeResources'
    if not seal.is_file() or seal.is_symlink() or not seal.stat().st_size:
        raise RuntimeError('Missing application resource seal / Falta sello de recursos')
    run(['/usr/bin/codesign', '--verify', '--deep', '--strict', '--verbose=4', bundle])
    # Resources can contain native code that deep verification does not enumerate.
    for target, version in runtime_signature_targets(bundle, worker):
        args = ['/usr/bin/codesign', '--verify', '--strict', '--verbose=4']
        if target.suffix == '.framework':
            args.append('--deep')
            if version is not None:
                args.append('--bundle-version=' + version)
        if release:
            args += ['-R', 'anchor apple generic and certificate leaf[field.1.2.840.113635.100.6.1.13] exists']
        run([*args, target])
    if release:
        run(['/usr/bin/codesign', '--verify', '--strict', '-R',
             'anchor apple generic and certificate leaf[field.1.2.840.113635.100.6.1.13] exists', bundle])
    assessment = subprocess.run(['/usr/sbin/spctl', '--assess', '--type', 'execute', '--verbose=4', str(bundle)],
                                timeout=90, capture_output=True, text=True)
    print('Gatekeeper / Evaluación:', assessment.returncode, assessment.stdout, assessment.stderr, flush=True)
    if release and assessment.returncode:
        raise RuntimeError('Gatekeeper rejected release / Gatekeeper rechazó la versión')


def smoke_extracted(root, platform, smoke, *, release=False):
    if platform == 'darwin':
        # Check the layout of the app on the mounted DMG itself. The bundle
        # executable name is declared in Info.plist and must be a basename.
        bundle = root / 'MooBeePhoneStudio.app'
        contents = bundle / 'Contents'
        with (contents / 'Info.plist').open('rb') as f:
            info = plistlib.load(f)
        name = info.get('CFBundleExecutable')
        if (info.get('CFBundleIdentifier') != 'com.moobee.phonestudio'
                or not isinstance(name, str) or name in ('', '.', '..')
                or '/' in name or '\\' in name):
            raise RuntimeError('Unexpected macOS bundle metadata')
        app = contents / 'MacOS' / name
        worker = contents / 'Resources' / 'runtime' / 'worker' / 'moobee-worker'
        for executable in (app, worker):
            if (not executable.is_file() or not os.access(executable, os.X_OK)
                    or not executable.resolve().is_relative_to(bundle.resolve())
                    or not executable.resolve().is_relative_to(root.resolve())):
                raise RuntimeError('Invalid macOS app or worker executable')
        verify_macos_signature(bundle, worker, release=release)
        smoke(worker.resolve())
        return
    worker_name = 'moobee-worker.exe' if platform == 'win32' else 'moobee-worker'
    app_name = 'moobee-phone-studio.exe' if platform == 'win32' else 'moobee-phone-studio'
    workers = [p for p in root.rglob(worker_name) if p.is_file() and p.parent.name == 'worker' and p.parent.parent.name == 'runtime']
    apps = [p for p in root.rglob(app_name) if p.is_file()]
    if len(workers) != 1 or len(apps) != 1:
        raise RuntimeError('Expected one packaged app and worker')
    if not workers[0].resolve().is_relative_to(root.resolve()) or not apps[0].resolve().is_relative_to(root.resolve()):
        raise RuntimeError('Package path escaped extraction root')
    smoke(workers[0].resolve())


def verify_installer(path, platform, smoke, *, release=False):
    path = path.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix='moobee-verify-') as tmp:
        root = Path(tmp)
        if platform == 'darwin':
            mount = root / 'mount'
            mount.mkdir()
            run(['hdiutil', 'attach', '-readonly', '-nobrowse', '-mountpoint', mount, path], stdout=subprocess.DEVNULL)
            try:
                smoke_extracted(mount, platform, smoke, release=release)
            finally:
                run(['hdiutil', 'detach', mount], stdout=subprocess.DEVNULL)
        elif platform == 'linux':
            if path.suffix == '.deb':
                run(['dpkg-deb', '-x', path, root])
            elif path.suffix == '.AppImage':
                # Tauri's newly generated trusted AppImage runtime extracts without FUSE.
                run([path, '--appimage-extract'], cwd=root, stdout=subprocess.DEVNULL)
            else:
                raise RuntimeError('Unsupported Linux installer')
            smoke_extracted(root, platform, smoke)
        elif platform == 'win32':
            if path.suffix.lower() == '.msi':
                run(['msiexec.exe', '/a', path, '/qn', 'TARGETDIR=' + str(root)])
            elif path.suffix.lower() == '.exe':
                seven = shutil.which('7z') or str(Path(os.environ.get('ProgramFiles', r'C:\Program Files')) / '7-Zip/7z.exe')
                run([seven, 'x', '-y', '-o' + str(root), path], stdout=subprocess.DEVNULL)
            else:
                raise RuntimeError('Unsupported Windows installer')
            smoke_extracted(root, platform, smoke)
        else:
            raise RuntimeError('Unsupported distribution platform')
    print('Installer extraction and worker smoke passed:', path.name, flush=True)


def write_checksums(bundle, paths):
    lines = []
    for path in paths:
        with path.open('rb') as f:
            digest = hashlib.file_digest(f, 'sha256').hexdigest()
        lines.append(f'{digest}  {path.relative_to(bundle).as_posix()}\n')
    (bundle / 'SHA256SUMS.txt').write_text(''.join(lines), encoding='utf-8')
