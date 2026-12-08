import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import packaged_worker
import build_distribution

ROOT = Path(__file__).resolve().parent

class PackagedWorkerTests(unittest.TestCase):
    def test_no_arbitrary_arguments(self):
        with patch('packaged_worker.android_service.inspect') as inspect:
            for args in ([], ['--shell'], ['--authorized-unlocked','extra']):
                self.assertEqual(packaged_worker.main(args), 2)
            inspect.assert_not_called()

    def test_missing_adb_is_structured_report(self):
        with subprocess.Popen([sys.executable, str(ROOT/'packaged_worker.py'), '--authorized-unlocked'],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                env={**os.environ,'PATH':''}) as worker:
            self.assertEqual(worker.wait(timeout=10), 0)
            r=json.loads(worker.stdout.read())
            self.assertEqual(r['status'],'adb_not_installed')
            self.assertFalse(r['device_modified'])
            self.assertEqual(r['frp_status'],'not_determined')

    def test_targets_and_worker_names(self):
        self.assertEqual(build_distribution.TARGETS, {'darwin':'dmg','win32':'msi,nsis','linux':'appimage,deb'})
        self.assertEqual(build_distribution.worker_name('win32'), 'moobee-worker.exe')
        self.assertEqual(build_distribution.worker_name('darwin'), 'moobee-worker')

    def test_packaged_feature_configuration(self):
        config=json.loads((ROOT/'native/src-tauri/tauri.distribution.conf.json').read_text())
        self.assertTrue(config['bundle']['active'])
        self.assertEqual(config['bundle']['resources'], {'runtime/worker/':'runtime/worker/'})

    def test_required_formats_cannot_be_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'msi').mkdir()
            (root/'msi'/'candidate.msi').write_bytes(b'fixture')
            with self.assertRaisesRegex(RuntimeError, 'nsis'):
                build_distribution.verify_bundles(root,'win32')
            (root/'nsis').mkdir()
            (root/'nsis'/'candidate.exe').write_bytes(b'fixture')
            build_distribution.verify_bundles(root,'win32')

    def test_dmg_only_output_does_not_require_intermediate_app(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'dmg').mkdir()
            dmg = root/'dmg'/'candidate.dmg'
            dmg.write_bytes(b'fixture')
            with patch('build_distribution.smoke_worker') as smoke:
                self.assertEqual(build_distribution.verify_bundles(root, 'darwin'), [dmg])
                smoke.assert_not_called()
            self.assertFalse((root/'macos').exists())
