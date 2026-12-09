"""Launch the native workspace, with explicit dependency repair and release mode."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys


MESSAGES = {
    'tools': ('Missing required tools: ', 'Faltan herramientas requeridas: '),
    'deps': ('Native dependencies missing or incompatible. Run: python3 launch.py --repair',
             'Dependencias nativas ausentes o incompatibles. Ejecute: python3 launch.py --repair'),
    'repair': ('Dependency installation failed; inspect npm output.', 'Falló la instalación; revise la salida de npm.'),
    'ok': ('Native prerequisites verified.', 'Requisitos nativos verificados.'),
    'build': ('Native release build failed.', 'Falló la compilación nativa.'),
    'binary': ('Release executable not found after build.', 'No se encontró el ejecutable compilado.'),
}


def message(key):
    return ' / '.join(MESSAGES[key])


def tool(name):
    return shutil.which('npm.cmd' if sys.platform == 'win32' and name == 'npm' else name)


def command(root, legacy=False):
    if legacy:
        return [sys.executable, str(root / 'app.py')], root
    npm = tool('npm')
    if not npm:
        raise RuntimeError(message('tools') + 'npm')
    return [npm, 'run', 'tauri', '--', 'dev'], root / 'native'


# Test the actual import entry points, not merely the presence of node_modules.
HASH_PROBE = '''import {sha256} from "@noble/hashes/sha2.js";
import {md5} from "@noble/hashes/legacy.js";
if (sha256(new Uint8Array()).length !== 32 || md5(new Uint8Array()).length !== 16) process.exit(1);'''


def dependencies_ok(native, npm, node):
    for cmd in ([npm, 'ls', '--depth=0', '--include=dev', '--json'],
                [node, '--input-type=module', '-e', HASH_PROBE],
                [npm, 'run', 'tauri', '--', '--version']):
        try:
            if subprocess.run(cmd, cwd=native, capture_output=True, timeout=30).returncode:
                return False
        except (OSError, subprocess.TimeoutExpired):
            return False
    return True


def preflight(native, *, repair=False):
    tools = {name: tool(name) for name in ('node', 'npm', 'cargo', 'rustc')}
    missing = [name for name, path in tools.items() if not path]
    if missing:
        raise RuntimeError(message('tools') + ', '.join(missing))
    npm, node = tools['npm'], tools['node']
    if not dependencies_ok(native, npm, node):
        if not repair:
            raise RuntimeError(message('deps'))
        if subprocess.run([npm, 'install', '--include=optional', '--include=dev', '--no-audit', '--no-fund'], cwd=native, timeout=300).returncode:
            raise RuntimeError(message('repair'))
        if not dependencies_ok(native, npm, node):
            raise RuntimeError(message('deps'))
    return npm


def release(root, npm, env, *, build_only=False):
    native = root / 'native'
    # Use a deterministic local target, regardless of CARGO_TARGET_DIR in the shell.
    target = native / 'src-tauri' / 'target'
    build_env = {**env, 'CARGO_TARGET_DIR': str(target)}
    if subprocess.call([npm, 'run', 'tauri', '--', 'build', '--no-bundle'], cwd=native, env=build_env):
        raise RuntimeError(message('build'))
    name = 'moobee-phone-studio.exe' if sys.platform == 'win32' else 'moobee-phone-studio'
    executable = target / 'release' / name
    if not executable.is_file():
        raise RuntimeError(message('binary'))
    print('Release executable / Ejecutable: ' + str(executable), flush=True)
    if build_only:
        return 0
    return subprocess.call([str(executable)], cwd=native, env=env)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--legacy', action='store_true', help='Explicitly open the older Python utility')
    mode.add_argument('--check', action='store_true', help='Check prerequisites without launching')
    mode.add_argument('--release', action='store_true', help='Build and launch compiled native app without Vite dev server')
    mode.add_argument('--build-release', action='store_true', help='Build compiled native app without launching or bundling')
    parser.add_argument('--repair', action='store_true', help='Allow npm install if native dependencies fail preflight')
    args = parser.parse_args(argv)
    if args.legacy and args.repair:
        parser.error('--repair applies only to the native application')
    try:
        root = Path(__file__).resolve().parent
        env = os.environ.copy()
        if args.legacy:
            cmd, cwd = command(root, True)
            return subprocess.call(cmd, cwd=cwd, env=env)
        npm = preflight(root / 'native', repair=args.repair)
        print(message('ok'), flush=True)
        if args.check:
            return 0
        env['MOOBEE_PYTHON'] = str(Path(sys.executable).resolve())
        if args.release or args.build_release:
            return release(root, npm, env, build_only=args.build_release)
        return subprocess.call([npm, 'run', 'tauri', '--', 'dev'], cwd=root / 'native', env=env)
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as error:
        print(error, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == '__main__':
    raise SystemExit(main())
