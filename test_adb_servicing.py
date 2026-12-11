import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zlib

import adb_servicing as svc

LISTING = b'List of devices attached\nabc device usb:1-2 product:x transport_id:7\n'
ADB = str(Path(sys.executable).resolve())  # synthetic runner; never invokes ADB

def png():
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I',zlib.crc32(kind+data))
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR', struct.pack('>IIBBBBB',1,1,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b'\x00\x00\x00\x00'))+chunk(b'IEND',b'')

class Fixture:
    def __init__(self, replies=None, listings=None):
        self.calls=[]; self.replies=replies or {}; self.listings=iter(listings) if listings else None
    def __call__(self, adb,args,limit,timeout):
        self.calls.append(args)
        if args==('devices','-l'): return next(self.listings,LISTING) if self.listings else LISTING
        if args not in self.replies: raise AssertionError(args)
        return self.replies[args]

class ServicingTests(unittest.TestCase):
    def test_registry_matches_gui(self):
        source=(Path(__file__).parent/'native/src/servicingCatalog.mjs').read_text(encoding='utf-8')
        for op in svc.OPERATIONS: self.assertIn("['"+op+"'",source)
    def test_authorization_and_confirmation_before_calls(self):
        f=Fixture()
        for op in svc.OPERATIONS:
            with self.assertRaises(ValueError): svc.perform(ADB,op,runner=f)
        for op in svc.CONFIRM:
            with self.assertRaises(ValueError): svc.perform(ADB,op,True,runner=f)
        self.assertEqual(f.calls,[])
    def test_only_single_usb_transport(self):
        self.assertEqual(svc.transport(LISTING),('abc','7'))
        for bad in [LISTING.replace(b'usb:1-2',b'network:x'),LISTING.replace(b' device ',b' unauthorized '),LISTING.replace(b'transport_id:7',b''),LISTING+b'other device usb:1-3 transport_id:8\n',LISTING.replace(b'transport_id:7',b'transport_id:0')]:
            with self.assertRaises(ValueError): svc.transport(bad)
    def test_check_and_start_server(self):
        f=Fixture({('start-server',):b''})
        self.assertEqual(svc.perform(ADB,'connection-check',True,runner=f)['status'],'single_authorized_usb_observed')
        self.assertEqual(svc.perform(ADB,'server-start',True,True,runner=f)['status'],'host_start_requested')
        self.assertNotIn('abc',json.dumps(svc.perform(ADB,'connection-check',True,runner=f)))
    def test_screenshot_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/'x.png'; data=png(); f=Fixture({('-t','7','exec-out','screencap','-p'):data})
            self.assertTrue(svc.png_valid(data)); self.assertFalse(svc.png_valid(data[:-1]))
            self.assertEqual(svc.perform(ADB,'screenshot',True,True,target,runner=f)['bytes'],len(data))
            self.assertEqual(target.read_bytes(),data)
            before=len(f.calls)
            with self.assertRaises(ValueError): svc.perform(ADB,'screenshot',True,True,target,runner=f)
            self.assertEqual(len(f.calls),before)
    def test_disconnect_discards_screenshot(self):
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/'x.png';f=Fixture({('-t','7','exec-out','screencap','-p'):png()},[LISTING,LISTING,LISTING.replace(b'transport_id:7',b'transport_id:8')])
            with self.assertRaises(ValueError): svc.perform(ADB,'screenshot',True,True,target,runner=f)
            self.assertFalse(target.exists())
    def test_public_file_export_and_path_rejection(self):
        p='/storage/emulated/0/Download/sample.txt'; prefix=('-t','7');f=Fixture({prefix+('shell','realpath',p):p.encode()+b'\n',prefix+('shell','test','-f',p):b'',prefix+('shell','stat','-c','%s',p):b'3\n',prefix+('exec-out','cat',p):b'abc'})
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/'sample.txt'
            for bad in ['../x','/data/x','-x','a;b','a b','a\\b']:
                with self.assertRaises(ValueError): svc.perform(ADB,'export-download',True,True,target,bad,runner=f)
            self.assertEqual(f.calls,[])
            self.assertEqual(svc.perform(ADB,'export-download',True,True,target,'sample.txt',runner=f)['bytes'],3)
            self.assertEqual(target.read_bytes(),b'abc')
            f.replies[prefix+('shell','realpath',p)]=b'/different/path\n'
            with self.assertRaises(ValueError): svc.perform(ADB,'export-download',True,True,Path(d)/'new.txt','sample.txt',runner=f)
    def test_reboot_is_normal_only(self):
        f=Fixture({('-t','7','reboot'):b''})
        self.assertEqual(svc.perform(ADB,'normal-reboot',True,True,runner=f)['status'],'reboot_requested_not_verified')
        self.assertEqual(f.calls[-1],('-t','7','reboot'))
        with self.assertRaises(ValueError): svc.perform(ADB,'normal-reboot',True,True,filename='recovery',runner=f)
    def test_app_inventory_and_version_codes(self):
        f=Fixture({('-t','7','shell','pm','list','packages','-3'):b'package:com.example.app\n',('-t','7','shell','pm','list','packages','-3','--show-versioncode'):b'package:com.example.app versionCode:42\n'})
        r=svc.perform(ADB,'app-inventory',True,runner=f)
        self.assertEqual(r['apps'],['com.example.app']);self.assertEqual(r['app_versions'],{'com.example.app':42})
    def test_actual_subprocess_bounds(self):
        self.assertEqual(svc.run(ADB,('-c','print("ok")'),1024,5).strip(),b'ok')
        with self.assertRaises(ValueError): svc.run(ADB,('-c','print("x"*10000)'),100,5)
        with self.assertRaises(subprocess.TimeoutExpired): svc.run(ADB,('-c','import time;time.sleep(10)'),100,.1)
    def test_remote_environment_removed(self):
        with patch.dict(os.environ,{'ADB_SERVER_SOCKET':'remote','ANDROID_SERIAL':'serial'}):
            self.assertNotIn('ADB_SERVER_SOCKET',svc.local_env());self.assertNotIn('ANDROID_SERIAL',svc.local_env())
    def test_cli_rejects_arbitrary_operations(self):
        with self.assertRaises(SystemExit): svc.main(['shell','--authorized-unlocked'])
        with self.assertRaises(SystemExit): svc.main(['connection-check'])

    def test_short_recording_fixed_operation_and_output(self):
        raw=b'\x00\x00\x00\x01\x67abc\x00\x00\x01\x68abc\x00\x00\x01\x65abc'
        args=('-t','7','exec-out','screenrecord','--output-format=h264','--time-limit','10','-')
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/'capture.h264';f=Fixture({args:raw})
            self.assertTrue(svc.annex_b_header(raw));self.assertFalse(svc.annex_b_header(b'bad'))
            with self.assertRaises(ValueError): svc.perform(ADB,'screen-record',True,True,Path(d)/'bad.mp4',runner=f)
            self.assertEqual(f.calls,[])
            r=svc.perform(ADB,'screen-record',True,True,target,runner=f)
            self.assertEqual(r['status'],'recording_saved_unverified_playback');self.assertEqual(target.read_bytes(),raw)
            with self.assertRaises(ValueError): svc.perform(ADB,'screen-record',True,True,target,runner=f)
    def test_recording_invalid_or_changed_transport_never_saves(self):
        args=('-t','7','exec-out','screenrecord','--output-format=h264','--time-limit','10','-')
        raw=b'\x00\x00\x01\x67a\x00\x00\x01\x68b\x00\x00\x01\x65c'
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'capture.h264'
            for f in [Fixture({args:b'not video'}),Fixture({args:raw},[LISTING,LISTING,LISTING.replace(b'transport_id:7',b'transport_id:8')])]:
                with self.assertRaises(ValueError): svc.perform(ADB,'screen-record',True,True,out,runner=f)
                self.assertFalse(out.exists())
