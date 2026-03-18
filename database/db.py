"""
database/db.py
Shared database helpers — imported by app.py AND all blueprints.
Keeping these here breaks the circular import between app.py ↔ api/*.py
"""
import sqlite3
import os
from flask import g, current_app


def get_db():
    """Return the SQLite connection for the current request context."""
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
    """Run a SELECT — returns a dict or list of dicts."""
    cur  = get_db().execute(sql, params)
    rows = [dict(r) for r in cur.fetchall()]
    return rows[0] if (one and rows) else (None if one else rows)


def mutate(sql, params=()):
    """Run INSERT / UPDATE / DELETE, commit, return lastrowid."""
    db  = get_db()
    cur = db.execute(sql, params)
    db.commit()
    return cur.lastrowid


def close_db(error=None):
    db = g.pop('db', None)
    if db:
        db.close()
