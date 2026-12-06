# Local persistence in SQLite with the stdlib only (no extra ORM dependency
# to install). Three tables:
#   prediction_history - one row per triage request (Triage page, API, batch)
#   synced_issues      - issues pulled from GitHub with the Sync action
#   queue_items        - the human-in-the-loop triage queue: a prediction a
#                        maintainer can confirm, correct, or dismiss
import json
import sqlite3
from datetime import datetime, timezone

from app.core.config import settings

def _conn():
    settings.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(settings.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS prediction_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL, body TEXT DEFAULT '',
        predicted_kind TEXT NOT NULL, confidence REAL DEFAULT 0,
        duplicates_json TEXT DEFAULT '[]',
        created_at TEXT NOT NULL)""")
    return conn

def add_history(title, body, predicted_kind, confidence, duplicates):
    conn = _conn()
    cur = conn.execute(
        'INSERT INTO prediction_history (title, body, predicted_kind, confidence, duplicates_json, created_at) VALUES (?,?,?,?,?,?)',
        (title, body or '', predicted_kind, confidence, json.dumps(duplicates),
         datetime.now(timezone.utc).isoformat()))
    conn.commit()
    rid = cur.lastrowid
    conn.close()
    return rid

def list_history(limit=100):
    conn = _conn()
    rows = conn.execute('SELECT * FROM prediction_history ORDER BY id DESC LIMIT ?', (limit,)).fetchall()
    conn.close()
    out = []
    for r in rows:
        d = dict(r)
        d['duplicates'] = json.loads(d.pop('duplicates_json') or '[]')
        out.append(d)
    return out

def clear_history():
    conn = _conn()
    conn.execute('DELETE FROM prediction_history')
    conn.commit()
    conn.close()

# ------------------------------------------------------- synced GitHub issues
def _conn2():
    conn = _conn()
    conn.execute("""CREATE TABLE IF NOT EXISTS synced_issues (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        repo TEXT NOT NULL, number INTEGER NOT NULL,
        title TEXT NOT NULL, body TEXT DEFAULT '', labels TEXT DEFAULT '',
        actual_kind TEXT, state TEXT, html_url TEXT, source TEXT DEFAULT 'sync',
        created_at TEXT, synced_at TEXT NOT NULL,
        UNIQUE(repo, number))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS queue_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        repo TEXT, number INTEGER,
        title TEXT NOT NULL, body TEXT DEFAULT '',
        predicted_kind TEXT NOT NULL, confidence REAL DEFAULT 0,
        duplicates_json TEXT DEFAULT '[]',
        status TEXT NOT NULL DEFAULT 'pending',
        corrected_kind TEXT,
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""")
    return conn

def _now():
    return datetime.now(timezone.utc).isoformat()

def upsert_synced_issue(issue, source='sync'):
    conn = _conn2()
    conn.execute('''INSERT INTO synced_issues
        (repo, number, title, body, labels, actual_kind, state, html_url, source, created_at, synced_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(repo, number) DO UPDATE SET title=excluded.title, body=excluded.body,
          labels=excluded.labels, actual_kind=excluded.actual_kind, state=excluded.state,
          html_url=excluded.html_url, synced_at=excluded.synced_at''',
        (issue['repo'], issue['number'], issue['title'], issue.get('body') or '',
         issue.get('labels') or '', issue.get('actual_kind'), issue.get('state'),
         issue.get('html_url'), source, issue.get('created_at'), _now()))
    conn.commit()
    conn.close()

def list_synced(repo=None, limit=500):
    conn = _conn2()
    q = 'SELECT * FROM synced_issues'
    args = []
    if repo:
        q += ' WHERE repo = ?'; args.append(repo)
    q += ' ORDER BY number DESC LIMIT ?'; args.append(limit)
    rows = [dict(r) for r in conn.execute(q, args).fetchall()]
    conn.close()
    return rows

def synced_repos():
    conn = _conn2()
    rows = conn.execute('SELECT repo, COUNT(*) AS n FROM synced_issues GROUP BY repo').fetchall()
    conn.close()
    return {r['repo']: r['n'] for r in rows}

# ------------------------------------------------------------- triage queue
def add_queue_item(repo, number, title, body, triage):
    # skip if this issue already sits un-decided in the queue
    conn = _conn2()
    if repo and number:
        row = conn.execute("SELECT id FROM queue_items WHERE repo=? AND number=? AND status='pending'",
                           (repo, number)).fetchone()
        if row:
            conn.close()
            return row['id']
    cur = conn.execute('''INSERT INTO queue_items
        (repo, number, title, body, predicted_kind, confidence, duplicates_json, created_at, updated_at)
        VALUES (?,?,?,?,?,?,?,?,?)''',
        (repo, number, title, body or '', triage['predicted_kind'], triage['confidence'],
         json.dumps(triage['duplicates']), _now(), _now()))
    conn.commit()
    rid = cur.lastrowid
    conn.close()
    return rid

def list_queue(status=None, limit=200):
    conn = _conn2()
    q = 'SELECT * FROM queue_items'
    args = []
    if status:
        q += ' WHERE status = ?'; args.append(status)
    q += ' ORDER BY id DESC LIMIT ?'; args.append(limit)
    out = []
    for r in conn.execute(q, args).fetchall():
        d = dict(r)
        d['duplicates'] = json.loads(d.pop('duplicates_json') or '[]')
        out.append(d)
    conn.close()
    return out

def queue_counts():
    conn = _conn2()
    rows = conn.execute('SELECT status, COUNT(*) AS n FROM queue_items GROUP BY status').fetchall()
    conn.close()
    counts = {'pending': 0, 'confirmed': 0, 'corrected': 0, 'dismissed': 0}
    for r in rows:
        counts[r['status']] = r['n']
    return counts

def decide_queue_item(item_id, status, corrected_kind=None):
    conn = _conn2()
    cur = conn.execute('UPDATE queue_items SET status=?, corrected_kind=?, updated_at=? WHERE id=?',
                       (status, corrected_kind, _now(), item_id))
    conn.commit()
    changed = cur.rowcount
    conn.close()
    return changed > 0

def corrected_items():
    conn = _conn2()
    rows = [dict(r) for r in conn.execute(
        "SELECT repo, number, title, body, corrected_kind FROM queue_items WHERE status='corrected'").fetchall()]
    conn.close()
    return rows
