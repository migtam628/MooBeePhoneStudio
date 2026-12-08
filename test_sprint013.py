"""Forced process-exit SQLite rollback test; synthetic records only."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from cases import Cases
from test_cases import report

CHILD = '''
import os, sys
from cases import Cases
if os.name == 'nt':
    from windows_owner_lab import use_user_default_owner
    changed = use_user_default_owner()
    print('lab_default_owner_changed=' + str(changed), flush=True)
store = Cases(sys.argv[1], windows_acl_lab=(os.name == 'nt'))
conn = store.connect()
conn.execute('PRAGMA journal_mode=DELETE')
conn.execute('PRAGMA synchronous=FULL')
conn.execute('PRAGMA cache_size=1')
conn.execute('PRAGMA cache_spill=ON')
conn.execute('BEGIN IMMEDIATE')
conn.execute("UPDATE cases SET status='closed' WHERE id=?", (sys.argv[2],))
# Spill dirty pages, so reopening must recover a real hot journal.
conn.execute("UPDATE crash_fixture SET data=zeroblob(16384)")
with open(os.path.join(sys.argv[1], 'history.sqlite3-journal'), 'rb') as f:
    assert f.read(8) == bytes.fromhex('d9d505f920a163d7')
os._exit(73)
'''

class Sprint013(unittest.TestCase):
    def test_forced_exit_rolls_back_case_update(self):
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root) / 'private'
            store = Cases(directory, windows_acl_lab=(os.name == 'nt'))
            try:
                key = store.create(report())
                conn = store.connect()
                try:
                    with conn:
                        conn.execute('CREATE TABLE crash_fixture (id INTEGER PRIMARY KEY, data BLOB)')
                        conn.executemany('INSERT INTO crash_fixture VALUES (?,?)', [(i, b'x'*16384) for i in range(16)])
                finally:
                    conn.close()
            finally:
                store.close()
            child = subprocess.run([sys.executable, '-c', CHILD, str(directory), key],
                                   capture_output=True, timeout=30)
            self.assertEqual(child.returncode, 73, 'Child did not reach forced exit: ' + child.stderr.decode(errors='replace')[-1000:])
            if os.name == 'nt':
                self.assertIn(b'lab_default_owner_changed=', child.stdout)
                print(child.stdout.decode(errors='replace').strip())
                from windows_acl import prepare_private_directory
                prepare_private_directory(directory)  # verify journal before SQLite recovery
            self.assertTrue((directory / 'history.sqlite3-journal').is_file())
            recovered = Cases(directory, windows_acl_lab=(os.name == 'nt'))
            try:
                rows = recovered.list()
                self.assertEqual([(r['id'], r['status']) for r in rows], [(key, 'open')])
                conn = recovered.connect()
                try:
                    self.assertEqual(conn.execute('PRAGMA integrity_check').fetchone()[0], 'ok')
                    self.assertEqual(conn.execute('SELECT data FROM crash_fixture ORDER BY id').fetchall(), [(b'x'*16384,)]*16)
                finally:
                    conn.close()
                recovered.change(key, 'close')
                self.assertEqual(recovered.list()[0]['status'], 'closed')
            finally:
                recovered.close()

if __name__ == '__main__': unittest.main()
