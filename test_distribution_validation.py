import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from build_distribution import ARTIFACTS
from distribution_validation import installer_paths, smoke_extracted, write_checksums
import packaged_worker


class DistributionValidationTests(unittest.TestCase):
    def test_installer_requires_unique_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'deb').mkdir(); (root/'appimage').mkdir()
            (root/'deb/a.deb').write_bytes(b'a')
            with self.assertRaises(RuntimeError): installer_paths(root, 'linux', ARTIFACTS)
            (root/'appimage/a.AppImage').write_bytes(b'b')
            paths = installer_paths(root, 'linux', ARTIFACTS)
            write_checksums(root, paths)
            self.assertIn(hashlib.sha256(b'a').hexdigest()+'  deb/a.deb', (root/'SHA256SUMS.txt').read_text())
            (root/'deb/b.deb').write_bytes(b'c')
            with self.assertRaises(RuntimeError): installer_paths(root, 'linux', ARTIFACTS)

    def test_extracted_worker_requires_app_and_fixed_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            worker = root/'runtime/worker/moobee-worker'
            worker.parent.mkdir(parents=True); worker.write_bytes(b'x')
            calls=[]
            with self.assertRaises(RuntimeError): smoke_extracted(root,'linux',calls.append)
            (root/'moobee-phone-studio').write_bytes(b'y')
            smoke_extracted(root,'linux',calls.append)
            self.assertEqual(calls,[worker.resolve()])

    def test_gui_discovery_does_not_search_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); candidate=root/'adb'; candidate.write_bytes(b'x'); candidate.chmod(0o700)
            with patch.dict(os.environ, {'PATH': str(root)}), patch.object(packaged_worker,'adb_candidates',return_value=()):
                self.assertIsNone(packaged_worker.resolve_adb())
            with patch.dict(os.environ, {'PATH': '/usr/bin'}), patch.object(packaged_worker,'adb_candidates',return_value=(candidate,)):
                if os.name != 'nt':
                    self.assertEqual(packaged_worker.resolve_adb(),str(candidate.resolve()))
                    candidate.chmod(0o777)
                    self.assertIsNone(packaged_worker.resolve_adb())
            with patch.dict(os.environ, {'PATH': ''}), patch.object(packaged_worker,'adb_candidates',return_value=(candidate,)):
                self.assertIsNone(packaged_worker.resolve_adb())

    def test_conventional_paths(self):
        home=Path('/example')
        self.assertEqual(packaged_worker.adb_candidates('darwin',home)[0],home/'Library/Android/sdk/platform-tools/adb')
        self.assertEqual(packaged_worker.adb_candidates('win32',home),(home/'AppData/Local/Android/Sdk/platform-tools/adb.exe',))
        self.assertEqual(packaged_worker.adb_candidates('unknown',home),())
