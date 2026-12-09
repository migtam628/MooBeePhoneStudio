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

    def test_signing_requires_explicit_release_identity(self):
        identity = 'Developer ID Application: Example (TEAM)'
        self.assertEqual(build_distribution.signing_identity('darwin',False,None,{}),'-')
        self.assertEqual(build_distribution.signing_identity('darwin',True,'profile',{'APPLE_SIGNING_IDENTITY':identity}),identity)
        for platform, release, profile, env in [('darwin',True,None,{}),('darwin',True,'profile',{'APPLE_SIGNING_IDENTITY':'-'}),('linux',True,'profile',{}),('darwin',False,'profile',{})]:
            with self.assertRaises(RuntimeError):
                build_distribution.signing_identity(platform,release,profile,env)

    def test_recovery_preserves_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp).resolve()/'worker'
            path.mkdir(); (path/'fixture').write_bytes(b'keep')
            build_distribution.recover_generated(path)
            self.assertFalse(path.exists())
            preserved = list(path.parent.glob('worker.previous-*'))
            self.assertEqual(len(preserved),1)
            self.assertEqual((preserved[0]/'fixture').read_bytes(),b'keep')

    def test_preflight_precedes_build(self):
        with patch('launch.preflight', side_effect=RuntimeError('dependencies')), patch('build_distribution.subprocess.run') as process:
            with self.assertRaisesRegex(RuntimeError,'dependencies'):
                build_distribution.main([])
            process.assert_not_called()

    def test_packaging_rejects_old_python(self):
        with patch('build_distribution.sys.version_info',(3,9,13)), patch('build_distribution.subprocess.run') as process:
            with self.assertRaises(SystemExit):
                build_distribution.main([])
            process.assert_not_called()

    @unittest.skipIf(os.name == 'nt', 'POSIX symlink fixture')
    def test_macos_dmg_preserves_generated_runtime_links_before_signing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            bundle = root/'bundle'
            app = bundle/'macos/MooBeePhoneStudio.app'
            runtime = app/'Contents/Resources/runtime/worker'
            runtime.mkdir(parents=True)
            (runtime/'old').write_bytes(b'old')
            stage = root/'stage'; stage.mkdir()
            (stage/'moobee-worker').write_bytes(b'worker')
            (stage/'alias').symlink_to('moobee-worker')
            def sign(a, w, identity):
                self.assertEqual(a,app); self.assertEqual(identity,'-')
                self.assertFalse((runtime/'old').exists())
                self.assertTrue((runtime/'alias').is_symlink())
                self.assertEqual(w.read_bytes(),b'worker')
            def image(args, **kwargs):
                src = Path(args[args.index('-srcfolder')+1])
                self.assertTrue((src/app.name/'Contents/Resources/runtime/worker/alias').is_symlink())
                Path(args[-1]).write_bytes(b'image')
            with patch('build_distribution.seal_macos_runtime',side_effect=sign) as sealed, patch('build_distribution.verify_macos_signature') as verified, patch('build_distribution.smoke_worker') as smoke, patch('build_distribution.subprocess.run',side_effect=image):
                dmg=build_distribution.create_macos_dmg(bundle,stage,'-','0.38.0')
                sealed.assert_called_once(); verified.assert_called_once(); smoke.assert_called_once()
                self.assertTrue(dmg.is_file())
