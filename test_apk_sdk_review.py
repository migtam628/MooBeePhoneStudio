import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from apk_sdk_review import review, parse_badging, parse_signers

BADGING="package: name='com.example.demo' versionCode='42' versionName='1.0'\nsdkVersion:'23'\ntargetSdkVersion:'35'\n"
SIGNER='a'*64

class ApkSdkTests(unittest.TestCase):
    def fixture(self, root):
        apk=root/'test.apk';apk.write_bytes(b'fixture only')
        tools=root/'build-tools';(tools/'lib').mkdir(parents=True)
        (tools/('aapt2.exe' if os.name=='nt' else 'aapt2')).touch()
        (tools/'lib/apksigner.jar').touch()
        java=root/'java';java.touch()
        return apk,tools,java

    def test_fixed_commands_same_snapshot_and_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            apk,tools,java=self.fixture(Path(tmp).resolve());calls=[]
            def runner(args):
                calls.append(args);self.assertEqual(args[-1].read_bytes(),b'fixture only');self.assertNotEqual(args[-1],apk)
                return (0,BADGING) if args[1:3]==['dump','badging'] else (0,f'Signer #1 certificate SHA-256 digest: {SIGNER}\n')
            result=review(apk,tools,java,SIGNER,runner)
            self.assertEqual(calls[1][1:6],['-jar',tools/'lib/apksigner.jar','verify','--verbose','--print-certs'])
            self.assertEqual(calls[0][-1],calls[1][-1]);self.assertFalse(calls[0][-1].exists())
            self.assertEqual(result['sha256'],hashlib.sha256(b'fixture only').hexdigest())
            self.assertEqual(result['manifest']['version_code'],42)
            self.assertEqual(result['signature'],'verified_by_sdk');self.assertTrue(result['reference_match']);self.assertFalse(result['publisher_authenticated'])

    def test_failed_signature_not_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            apk,tools,java=self.fixture(Path(tmp).resolve())
            result=review(apk,tools,java,SIGNER,lambda a:(0,BADGING) if a[1]=='dump' else (1,'not verified'))
            self.assertEqual(result['signature'],'not_verified');self.assertIsNone(result['reference_match'])

    def test_multisigner_not_single_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            apk,tools,java=self.fixture(Path(tmp).resolve())
            result=review(apk,tools,java,SIGNER,lambda a:(0,BADGING) if a[1]=='dump' else (0,f'Signer #1 certificate SHA-256 digest: {SIGNER}\nSigner #2 certificate SHA-256 digest: {"b"*64}\n'))
            self.assertFalse(result['reference_match'])

    def test_invalid_manifest_and_missing_signer_fail_closed(self):
        for s in ['',BADGING+BADGING]:
            with self.assertRaises(ValueError):parse_badging(s)
        with self.assertRaises(ValueError):parse_signers('success without digest')

    def test_missing_sdk_is_not_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            apk,tools,java=self.fixture(Path(tmp).resolve())
            (tools/'lib/apksigner.jar').unlink()
            with self.assertRaises(ValueError):review(apk,tools,java)
