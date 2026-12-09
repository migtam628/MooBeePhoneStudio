import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
import launch


class TestLauncher(unittest.TestCase):
    def test_native_is_default_and_no_fallback(self):
        root=Path('/example')
        with patch('launch.tool', return_value=None):
            with self.assertRaises(RuntimeError): launch.command(root)
        with patch('launch.tool', return_value='/npm'):
            cmd,cwd=launch.command(root)
            self.assertEqual(cmd[1:],['run','tauri','--','dev'])
            self.assertEqual(cwd,root/'native')

    def test_legacy_explicit(self):
        root=Path('/example')
        cmd,cwd=launch.command(root,legacy=True)
        self.assertEqual(cmd[1],str(root/'app.py'))
        self.assertEqual(cwd,root)

    def test_missing_tool_never_repairs(self):
        with patch('launch.tool', return_value=None), patch('launch.subprocess.run') as run:
            with self.assertRaisesRegex(RuntimeError, 'cargo'): launch.preflight(Path('/native'), repair=True)
            run.assert_not_called()

    def test_missing_hash_import_detected(self):
        with patch('launch.subprocess.run', side_effect=[Mock(returncode=0),Mock(returncode=1)]) as run:
            self.assertFalse(launch.dependencies_ok(Path('/native'),'/npm','/node'))
            self.assertIn('@noble/hashes/sha2.js',run.call_args.args[0][-1])

    def test_no_implicit_network_repair(self):
        with patch('launch.tool',return_value='/tool'),patch('launch.dependencies_ok',return_value=False),patch('launch.subprocess.run') as run:
            with self.assertRaisesRegex(RuntimeError,'--repair'): launch.preflight(Path('/native'))
            run.assert_not_called()

    def test_explicit_repair_rechecks(self):
        with patch('launch.tool',return_value='/tool'),patch('launch.dependencies_ok',side_effect=[False,True]) as check,patch('launch.subprocess.run',return_value=Mock(returncode=0)) as run:
            self.assertEqual(launch.preflight(Path('/native'),repair=True),'/tool')
            self.assertEqual(check.call_count,2)
            self.assertEqual(run.call_args.args[0],['/tool','install','--include=optional','--include=dev','--no-audit','--no-fund'])

    def test_failed_repair_fails_closed(self):
        with patch('launch.tool',return_value='/tool'),patch('launch.dependencies_ok',return_value=False),patch('launch.subprocess.run',return_value=Mock(returncode=1)):
            with self.assertRaisesRegex(RuntimeError,'installation failed'): launch.preflight(Path('/native'),repair=True)

    def test_release_uses_compiled_executable_and_fixed_interpreter_env(self):
        with tempfile.TemporaryDirectory() as tmp,patch('launch.subprocess.call',return_value=0) as call,patch('launch.sys.platform','linux'):
            root=Path(tmp); exe=root/'native/src-tauri/target/release/moobee-phone-studio';exe.parent.mkdir(parents=True);exe.touch()
            env={'MOOBEE_PYTHON':'/trusted/python'}
            self.assertEqual(launch.release(root,'/npm',env),0)
            self.assertEqual(call.call_args_list[0].args[0],['/npm','run','tauri','--','build','--no-bundle'])
            self.assertEqual(call.call_args_list[1].args[0],[str(exe)])
            self.assertEqual(call.call_args_list[1].kwargs['env'],env)

    def test_release_build_only_does_not_launch(self):
        with tempfile.TemporaryDirectory() as tmp,patch('launch.subprocess.call',return_value=0) as call,patch('launch.sys.platform','win32'):
            root=Path(tmp); exe=root/'native/src-tauri/target/release/moobee-phone-studio.exe';exe.parent.mkdir(parents=True);exe.touch()
            self.assertEqual(launch.release(root,'/npm',{},build_only=True),0)
            call.assert_called_once()

    def test_missing_tauri_native_binding_detected(self):
        with patch('launch.subprocess.run', side_effect=[Mock(returncode=0),Mock(returncode=0),Mock(returncode=1)]) as run:
            self.assertFalse(launch.dependencies_ok(Path('/native'),'/npm','/node'))
            self.assertEqual(run.call_args.args[0], ['/npm','run','tauri','--','--version'])
