import hashlib
import tempfile
import unittest
from pathlib import Path
from firmware_checksum import check

class ChecksumTest(unittest.TestCase):
    def test_match_and_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'fixture.zip'; p.write_bytes(b'fixture'*200000)
            r=check(p,hashlib.sha256(p.read_bytes()).hexdigest().upper())
            self.assertTrue(r['match']); self.assertFalse(r['publisher_verified'])
            self.assertFalse(check(p,'0'*64)['match'])
    def test_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError): check(d,'0'*64)
            with self.assertRaises(ValueError): check(d,'abc')
