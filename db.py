"""
WanderCheap — Database helpers
Imported by blueprints instead of app.py to avoid circular imports.
"""
import sqlite3
from flask import g, current_app


def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(
            current_app.config['DATABASE'],
            detect_types=sqlite3.PARSE_DECLTYPES
        )
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
        g.db.execute("PRAGMA journal_mode = WAL")
    return g.db


def query(sql, params=(), one=False):
    cur  = get_db().execute(sql, params)
    rows = [dict(r) for r in cur.fetchall()]
    return rows[0] if (one and rows) else (None if one else rows)


def mutate(sql, params=()):
    db  = get_db()
    cur = db.execute(sql, params)
    db.commit()
    return cur.lastrowid
