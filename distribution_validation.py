"""Inspect and smoke-test our own newly built installer candidates, never arbitrary archives."""
import hashlib
import os
from pathlib import Path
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


def smoke_extracted(root, platform, smoke):
    worker_name = 'moobee-worker.exe' if platform == 'win32' else 'moobee-worker'
    app_name = 'moobee-phone-studio.exe' if platform == 'win32' else 'moobee-phone-studio'
    workers = [p for p in root.rglob(worker_name) if p.is_file() and p.parent.name == 'worker' and p.parent.parent.name == 'runtime']
    apps = [p for p in root.rglob(app_name) if p.is_file()]
    if len(workers) != 1 or len(apps) != 1:
        raise RuntimeError('Expected one packaged app and worker')
    if not workers[0].resolve().is_relative_to(root.resolve()) or not apps[0].resolve().is_relative_to(root.resolve()):
        raise RuntimeError('Package path escaped extraction root')
    smoke(workers[0].resolve())


def verify_installer(path, platform, smoke):
    path = path.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix='moobee-verify-') as tmp:
        root = Path(tmp)
        if platform == 'darwin':
            mount = root / 'mount'
            mount.mkdir()
            run(['hdiutil', 'attach', '-readonly', '-nobrowse', '-mountpoint', mount, path], stdout=subprocess.DEVNULL)
            try:
                smoke_extracted(mount, platform, smoke)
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
