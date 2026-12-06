"""Local owner-authorized case records; no raw identifiers or free-text notes."""
import argparse
import datetime
import json
import os
import sqlite3
import uuid
from pathlib import Path
from acceptance import review, MAX_BYTES
from studio import History, summary


class Cases:
    def __init__(self, directory=None, session_only=False, *, windows_acl_lab=False):
        self.history = History(directory, session_only, windows_acl_lab=windows_acl_lab)

    def connect(self):
        conn = self.history._connect()
        conn.execute('CREATE TABLE IF NOT EXISTS cases (id TEXT PRIMARY KEY, utc TEXT NOT NULL, status TEXT NOT NULL, evidence TEXT NOT NULL)')
        return conn

    def close(self):
        self.history.close()

    def create(self, report):
        review(report)
        case_id = str(uuid.uuid4())
        conn = self.connect()
        try:
            with conn:
                conn.execute('BEGIN IMMEDIATE')
                if conn.execute('SELECT COUNT(*) FROM cases').fetchone()[0] >= 100:
                    raise ValueError('Case limit reached; delete a case first')
                conn.execute('INSERT INTO cases VALUES (?,?,?,?)', (case_id, datetime.datetime.now(datetime.timezone.utc).isoformat(), 'open', json.dumps(summary(report))))
        finally:
            conn.close()
        return case_id

    def list(self):
        conn = self.connect()
        try:
            return [dict(id=i, utc=t, status=s, evidence=json.loads(e)) for i,t,s,e in conn.execute('SELECT id,utc,status,evidence FROM cases ORDER BY utc DESC LIMIT 100')]
        finally:
            conn.close()

    def change(self, case_id, action):
        conn = self.connect()
        try:
            with conn:
                if action == 'close':
                    cursor = conn.execute("UPDATE cases SET status='closed' WHERE id=?", (case_id,))
                elif action == 'delete':
                    cursor = conn.execute('DELETE FROM cases WHERE id=?', (case_id,))
                else:
                    raise ValueError('Unknown case action')
                if not cursor.rowcount:
                    raise ValueError('Case not found')
        finally:
            conn.close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['create','list','close','delete'])
    p.add_argument('value', nargs='?')
    p.add_argument('--authorized', action='store_true')
    a = p.parse_args()
    if os.name == 'nt':
        p.exit(2, 'Windows cases are session-only in the desktop UI.\n')
    store = Cases()
    try:
        if a.action == 'create':
            if not a.authorized or not a.value:
                raise ValueError('Explicit authorization and report required')
            with Path(a.value).open('rb') as f:
                raw = f.read(MAX_BYTES+1)
            if len(raw) > MAX_BYTES:
                raise ValueError('Report too large')
            print(store.create(json.loads(raw)))
        elif a.action == 'list':
            print(json.dumps(store.list(), indent=2))
        elif a.value:
            store.change(a.value, a.action)
        else:
            raise ValueError('Case ID required')
    except (OSError, ValueError, RecursionError, sqlite3.Error):
        p.exit(2, 'Case operation rejected. Check authorization, report and private storage.\n')


if __name__ == '__main__':
    main()
