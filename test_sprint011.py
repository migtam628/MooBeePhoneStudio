import hashlib
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
from package_review import compare_package
from windows_acl import failure_stage


class Sprint011(unittest.TestCase):
    def test_acl_policy_diagnostics_are_private(self):
        for kind in ('dir', 'file'):
            for name in ('owner','protection','rule_count','principal','access_type','rights','propagation','inheritance'):
                stage = kind + '_' + name
                self.assertEqual(failure_stage('MPS_PRIVATE_FAIL:' + stage), stage)
        self.assertEqual(failure_stage('MPS_PRIVATE_FAIL:dir_owner:C:/private'), 'subprocess')

    def test_package_digest_match_and_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'example.exe'; p.write_bytes(b'synthetic fixture')
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
            result = compare_package(p, digest.upper())
            self.assertTrue(result['reference_match'])
            self.assertFalse(result['installed']); self.assertFalse(result['oem_identity_verified'])
            self.assertNotIn(str(p), str(result))
            self.assertFalse(compare_package(p, '0'*64)['reference_match'])

    def test_invalid_reference_and_large_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'example.exe'; p.write_bytes(b'fixture')
            with self.assertRaises(ValueError): compare_package(p, 'bad')
            with patch('package_review.MAX_BYTES', 1):
                with self.assertRaises(ValueError): compare_package(p, '0'*64)

    def test_directory_is_not_package(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError): compare_package(d, '0'*64)


if __name__ == '__main__': unittest.main()
