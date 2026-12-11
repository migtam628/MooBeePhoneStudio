"""Exercise the actual embedded worker bootstrap with mock read-only operations."""
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

BOOT = re.search(r'const SERVICE_BOOTSTRAP: &str = r#"(.*?)"#;',
                 (Path(__file__).parent/'native/src-tauri/src/main.rs').read_text(), re.S).group(1)
HEALTH = 'def run(*args): return "ok"\n'

class BootstrapTest(unittest.TestCase):
    def worker(self, source):
        return subprocess.Popen([sys.executable, '-I', '-c', BOOT, HEALTH, source],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    def test_cancel_blocks_subsequent_query(self):
        source = '''import moobee_android_health as h, time, json
print('ready', flush=True)
time.sleep(.5)
try:
    h.run('mock')
except ValueError:
    print(json.dumps({'cancelled': True}), flush=True)
'''
        with self.worker(source) as p:
            self.assertEqual(p.stdout.readline().strip(), 'ready')
            p.stdin.write('x'); p.stdin.flush()
            self.assertEqual(json.loads(p.stdout.readline()), {'cancelled': True})
            self.assertEqual(p.wait(timeout=5), 0)
    def test_normal_exit_with_open_control_pipe(self):
        with self.worker("import moobee_android_health as h; print(h.run('mock'), flush=True)") as p:
            self.assertEqual(p.stdout.readline().strip(), 'ok')
            self.assertEqual(p.wait(timeout=5), 0)

    def test_structured_non_success_exit_is_delivered(self):
        with self.worker("import json; print(json.dumps({'status':'partial'})); raise SystemExit(1)") as p:
            self.assertEqual(json.loads(p.stdout.readline()), {'status':'partial'})
            self.assertEqual(p.wait(timeout=5), 0)
