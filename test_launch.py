import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import launch

class TestLauncher(unittest.TestCase):
    def test_native_is_default_and_no_fallback(self):
        with tempfile.TemporaryDirectory() as directory, patch('launch.shutil.which', return_value='/npm'):
            root=Path(directory)
            with self.assertRaises(RuntimeError): launch.command(root)
            (root/'native/node_modules/@tauri-apps/cli').mkdir(parents=True)
            cmd,cwd=launch.command(root)
            self.assertEqual(cmd[1:],['run','tauri','--','dev'])
            self.assertEqual(cwd,root/'native')
    def test_legacy_explicit(self):
        root=Path('/example')
        cmd,cwd=launch.command(root,legacy=True)
        self.assertEqual(cmd[1],str(root/'app.py'))
        self.assertEqual(cwd,root)
