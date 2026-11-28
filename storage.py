import json
import sqlite3
from pathlib import Path
from engine import now

DB = Path(__file__).resolve().parent / 'requests.sqlite3'

def connect(path=None):
    db = sqlite3.connect(path or DB)
    db.row_factory = sqlite3.Row
    db.execute('CREATE TABLE IF NOT EXISTS requests (id INTEGER PRIMARY KEY, created_at TEXT NOT NULL, request_json TEXT NOT NULL, assessment_json TEXT NOT NULL, current_decision TEXT NOT NULL)')
    return db

def save(request, assessment, path=None):
    with connect(path) as db:
        cur = db.execute('INSERT INTO requests(created_at,request_json,assessment_json,current_decision) VALUES(?,?,?,?)', (now(), json.dumps(request), json.dumps(assessment), assessment['decision']))
        return cur.lastrowid

def list_requests(path=None):
    with connect(path) as db:
        rows = db.execute('SELECT * FROM requests ORDER BY id DESC').fetchall()
    return [dict(r) | {'request': json.loads(r['request_json']), 'assessment': json.loads(r['assessment_json'])} for r in rows]


def override(request_id, new_decision, reviewer, reason, path=None):
    if new_decision not in {'Approve', 'Reject', 'Needs review'}:
        raise ValueError('Invalid decision')
    if not reviewer.strip() or len(reason.strip()) < 10:
        raise ValueError('Reviewer and a reason of at least 10 characters are required')
    with connect(path) as db:
        row = db.execute('SELECT current_decision, assessment_json FROM requests WHERE id=?', (request_id,)).fetchone()
        if row is None:
            raise ValueError('Unknown request')
        if new_decision == row['current_decision']:
            raise ValueError('Select a different decision')
        db.execute('CREATE TABLE IF NOT EXISTS overrides (id INTEGER PRIMARY KEY, request_id INTEGER NOT NULL, original_decision TEXT NOT NULL, previous_decision TEXT NOT NULL, new_decision TEXT NOT NULL, reviewer TEXT NOT NULL, reason TEXT NOT NULL, created_at TEXT NOT NULL)')
        db.execute('INSERT INTO overrides(request_id,original_decision,previous_decision,new_decision,reviewer,reason,created_at) VALUES(?,?,?,?,?,?,?)', (request_id, json.loads(row['assessment_json'])['decision'], row['current_decision'], new_decision, reviewer.strip(), reason.strip(), now()))
        db.execute('UPDATE requests SET current_decision=? WHERE id=?', (new_decision, request_id))


def audit(request_id, path=None):
    with connect(path) as db:
        exists = db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='overrides'").fetchone()
        return [dict(r) for r in db.execute('SELECT * FROM overrides WHERE request_id=? ORDER BY id', (request_id,))] if exists else []
