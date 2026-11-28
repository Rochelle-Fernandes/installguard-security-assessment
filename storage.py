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
