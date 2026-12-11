import hashlib
import os
import plistlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from build_distribution import ARTIFACTS
from distribution_validation import installer_paths, smoke_extracted, write_checksums, verify_installer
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

    def test_mounted_dmg_bundle_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            contents = root/'MooBeePhoneStudio.app/Contents'
            app = contents/'MacOS/moobee-phone-studio'
            worker = contents/'Resources/runtime/worker/moobee-worker'
            for exe in (app, worker):
                exe.parent.mkdir(parents=True); exe.write_bytes(b'fixture'); exe.chmod(0o700)
            plist = contents/'Info.plist'
            info = {'CFBundleIdentifier': 'com.moobee.phonestudio', 'CFBundleExecutable': app.name}
            plist.write_bytes(plistlib.dumps(info))
            calls = []
            with patch('distribution_validation.verify_macos_signature') as verify:
                smoke_extracted(root, 'darwin', calls.append)
                verify.assert_called_once()
            self.assertEqual(calls, [worker.resolve()])
            info['CFBundleExecutable'] = '../outside'
            plist.write_bytes(plistlib.dumps(info))
            with self.assertRaises(RuntimeError): smoke_extracted(root, 'darwin', calls.append)

    def test_dmg_detaches_on_failed_smoke(self):
        with tempfile.TemporaryDirectory() as tmp:
            dmg = Path(tmp)/'candidate.dmg'; dmg.write_bytes(b'fixture')
            with patch('distribution_validation.run') as command, patch('distribution_validation.smoke_extracted', side_effect=RuntimeError('fixture')):
                with self.assertRaisesRegex(RuntimeError, 'fixture'):
                    verify_installer(dmg, 'darwin', None)
                self.assertEqual(command.call_args_list[0].args[0][:2], ['hdiutil','attach'])
                self.assertEqual(command.call_args_list[-1].args[0][:2], ['hdiutil','detach'])

    def test_signature_requires_resource_seal_before_execution(self):
        from distribution_validation import verify_macos_signature
        with tempfile.TemporaryDirectory() as tmp:
            app = Path(tmp).resolve()/'MooBeePhoneStudio.app'
            worker = app/'Contents/Resources/runtime/worker/moobee-worker'
            worker.parent.mkdir(parents=True); worker.write_bytes(b'fixture')
            with patch('distribution_validation.run') as command:
                with self.assertRaisesRegex(RuntimeError, 'resource seal'):
                    verify_macos_signature(app, worker)
                command.assert_not_called()

    def test_signature_checks_nested_macho_and_gatekeeper_release(self):
        from distribution_validation import verify_macos_signature
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as tmp:
            app = Path(tmp).resolve()/'MooBeePhoneStudio.app'
            worker = app/'Contents/Resources/runtime/worker/moobee-worker'
            worker.parent.mkdir(parents=True); worker.write_bytes(b'fixture')
            library = worker.parent/'runtime.dylib'; library.write_bytes(bytes.fromhex('cffaedfe'))
            seal = app/'Contents/_CodeSignature/CodeResources'
            seal.parent.mkdir(); seal.write_bytes(b'seal')
            with patch('distribution_validation.run') as command, patch('distribution_validation.subprocess.run', return_value=Mock(returncode=3, stdout='', stderr='rejected')):
                verify_macos_signature(app, worker)
                self.assertIn('--deep', command.call_args_list[0].args[0])
                self.assertIn(library, [c.args[0][-1] for c in command.call_args_list])
                with self.assertRaisesRegex(RuntimeError, 'Gatekeeper rejected'):
                    verify_macos_signature(app, worker, release=True)

    def test_signature_failure_prevents_smoke(self):
        from distribution_validation import verify_macos_signature
        with tempfile.TemporaryDirectory() as tmp:
            app = Path(tmp).resolve()/'MooBeePhoneStudio.app'
            worker = app/'Contents/Resources/runtime/worker/moobee-worker'
            worker.parent.mkdir(parents=True); worker.write_bytes(b'fixture')
            seal = app/'Contents/_CodeSignature/CodeResources'
            seal.parent.mkdir(); seal.write_bytes(b'seal')
            import subprocess
            with patch('distribution_validation.run', side_effect=subprocess.CalledProcessError(1, 'codesign')), patch('distribution_validation.subprocess.run') as gate:
                with self.assertRaises(subprocess.CalledProcessError):
                    verify_macos_signature(app, worker)
                gate.assert_not_called()

    def test_versioned_framework_is_verified_as_bundle_not_bare_binary(self):
        from distribution_validation import verify_macos_signature
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as tmp:
            app = Path(tmp).resolve()/'MooBeePhoneStudio.app'
            worker = app/'Contents/Resources/runtime/worker/moobee-worker'
            worker.parent.mkdir(parents=True); worker.write_bytes(b'fixture')
            framework = worker.parent/'_internal/Python.framework'
            version = framework/'Versions/3.12'
            version.mkdir(parents=True)
            binary = version/'Python'; binary.write_bytes(bytes.fromhex('cffaedfe'))
            helper = version/'helper.dylib'; helper.write_bytes(bytes.fromhex('cffaedfe'))
            seal = app/'Contents/_CodeSignature/CodeResources'
            seal.parent.mkdir(); seal.write_bytes(b'seal')
            with patch('distribution_validation.run') as command, patch('distribution_validation.subprocess.run', return_value=Mock(returncode=0, stdout='', stderr='')):
                verify_macos_signature(app, worker, release=True)
                args = [c.args[0] for c in command.call_args_list]
                self.assertTrue(any(a[-1]==framework and '--bundle-version=3.12' in a and '--deep' in a and '-R' in a for a in args))
                self.assertTrue(any(a[-1]==helper and '-R' in a for a in args))
                self.assertFalse(any(a[-1]==binary for a in args))

    def test_framework_failure_still_rejects_package(self):
        from distribution_validation import verify_macos_signature
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            app = Path(tmp).resolve()/'MooBeePhoneStudio.app'
            worker = app/'Contents/Resources/runtime/worker/moobee-worker'
            worker.parent.mkdir(parents=True); worker.write_bytes(b'fixture')
            framework = worker.parent/'Python.framework'
            binary = framework/'Versions/3.12/Python'; binary.parent.mkdir(parents=True)
            binary.write_bytes(bytes.fromhex('cffaedfe'))
            seal = app/'Contents/_CodeSignature/CodeResources'
            seal.parent.mkdir(); seal.write_bytes(b'seal')
            def verify(args):
                if args[-1] == framework: raise subprocess.CalledProcessError(1, 'codesign')
            with patch('distribution_validation.run', side_effect=verify), patch('distribution_validation.subprocess.run') as gate:
                with self.assertRaises(subprocess.CalledProcessError): verify_macos_signature(app, worker)
                gate.assert_not_called()

    def test_runtime_signs_inner_code_before_framework_and_outer_app(self):
        from distribution_validation import seal_macos_runtime
        with tempfile.TemporaryDirectory() as tmp:
            app = Path(tmp).resolve()/'MooBeePhoneStudio.app'
            worker = app/'Contents/Resources/runtime/worker/moobee-worker'
            worker.parent.mkdir(parents=True); worker.write_bytes(b'fixture')
            framework = worker.parent/'Python.framework'
            version = framework/'Versions/3.12'; version.mkdir(parents=True)
            (version/'Python').write_bytes(bytes.fromhex('cffaedfe'))
            helper = version/'helper.dylib'; helper.write_bytes(bytes.fromhex('cffaedfe'))
            with patch('distribution_validation.run') as command:
                seal_macos_runtime(app, worker, '-')
            args = [c.args[0] for c in command.call_args_list]
            self.assertEqual(args[-1][-1], app)
            self.assertLess(next(i for i,a in enumerate(args) if a[-1]==helper),next(i for i,a in enumerate(args) if a[-1]==framework))
            self.assertTrue(any(a[-1]==framework and '--bundle-version=3.12' in a for a in args))
