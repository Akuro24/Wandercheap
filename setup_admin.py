"""
WanderCheap — Admin Setup Script
=================================
Run this to create or reset your admin login:

    python setup_admin.py

Works on Windows, Mac and Linux.
"""
import hashlib
import secrets
import sqlite3
import os
import sys
import getpass

# Resolve paths relative to this file — works from any directory
HERE    = os.path.dirname(os.path.abspath(__file__))
DB_DIR  = os.path.join(HERE, 'database')
DB_PATH = os.path.join(DB_DIR, 'wandercheap.db')
SCHEMA  = os.path.join(DB_DIR, 'schema.sql')
SEED    = os.path.join(DB_DIR, 'seed.sql')


def _hash(password: str, salt: str) -> str:
    """SHA-256 hash used by auth.py — must stay identical."""
    return hashlib.sha256(f"{salt}{password}{salt}".encode()).hexdigest()


def ensure_database():
    """Create DB + schema + seed data if the database doesn't exist."""
    # Check if DB file exists and has the settings table
    if os.path.exists(DB_PATH) and os.path.getsize(DB_PATH) > 0:
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.execute("SELECT 1 FROM settings LIMIT 1")
            conn.close()
            return  # DB is fine, nothing to do
        except sqlite3.OperationalError:
            print("  Database exists but is missing tables — rebuilding...")

    print("  Creating database...")
    if not os.path.exists(SCHEMA):
        print(f"\n  ERROR: schema.sql not found at:\n  {SCHEMA}")
        print("  Make sure you run this script from the project root folder.")
        print("  Example:  cd wandercheap-backend && python setup_admin.py\n")
        sys.exit(1)

    conn = sqlite3.connect(DB_PATH)
    with open(SCHEMA, encoding='utf-8') as f:
        conn.executescript(f.read())
    if os.path.exists(SEED):
        with open(SEED, encoding='utf-8') as f:
            conn.executescript(f.read())
    conn.commit()
    conn.close()
    print(f"  Database created. ({os.path.getsize(DB_PATH) // 1024} KB)\n")


def setup_admin():
    print()
    print("  WanderCheap — Admin Account Setup")
    print("  ==================================")
    print()

    ensure_database()

    conn = sqlite3.connect(DB_PATH)

    # Check if an admin already exists
    existing = conn.execute(
        "SELECT value FROM settings WHERE key = 'admin_username'"
    ).fetchone()

    if existing:
        print(f"  An admin account already exists: '{existing[0]}'")
        answer = input("  Reset it? (y/N): ").strip().lower()
        if answer != 'y':
            print("\n  Cancelled. Your existing login was not changed.\n")
            conn.close()
            return

    # Get username
    print()
    while True:
        username = input("  Username (e.g. brandon): ").strip().lower()
        if len(username) >= 3:
            break
        print("  Must be at least 3 characters.\n")

    # Get password
    while True:
        try:
            password = getpass.getpass("  Password (hidden): ")
        except Exception:
            # Fallback if getpass fails (some Windows terminals)
            password = input("  Password (visible): ").strip()
        if len(password) >= 8:
            break
        print("  Must be at least 8 characters.\n")

    # Confirm password
    while True:
        try:
            confirm = getpass.getpass("  Confirm password: ")
        except Exception:
            confirm = input("  Confirm password (visible): ").strip()
        if confirm == password:
            break
        print("  Passwords do not match. Try again.\n")

    # Hash and store
    salt    = secrets.token_hex(16)
    pw_hash = _hash(password, salt)

    # Sanity check — hash must be exactly 64 chars
    if len(pw_hash) != 64:
        print(f"\n  ERROR: hash is {len(pw_hash)} chars (expected 64). Please report this.")
        conn.close()
        sys.exit(1)

    for key, val in [
        ('admin_username',      username),
        ('admin_password_hash', pw_hash),
        ('admin_salt',          salt),
        ('admin_last_login',    ''),
    ]:
        conn.execute(
            "INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)",
            (key, val)
        )

    conn.commit()

    # Verify it was stored correctly
    stored = conn.execute(
        "SELECT value FROM settings WHERE key = 'admin_password_hash'"
    ).fetchone()
    conn.close()

    if not stored or len(stored[0]) != 64:
        print("\n  ERROR: password was not saved correctly. Please try again.")
        sys.exit(1)

    print()
    print("  Admin account ready!")
    print()
    print(f"  Username : {username}")
    print(f"  Password : {'*' * len(password)}")
    print()
    print("  Start the server:   python app.py")
    print("  Open in browser:    http://localhost:5000/admin")
    print()


if __name__ == '__main__':
    setup_admin()
