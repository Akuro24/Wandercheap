"""
WanderCheap — Admin Setup Script
Run once after deploying:  python setup_admin.py

Creates (or resets) the admin username and password stored
securely in the SQLite settings table (SHA-256 + random salt).
"""
import hashlib
import secrets
import sqlite3
import os
import getpass

DB_PATH = os.path.join(os.path.dirname(__file__), 'database', 'wandercheap.db')


def setup_admin():
    if not os.path.exists(DB_PATH):
        print("❌  Database not found. Run  python database/init_db.py  first.")
        return

    print("\n══════════════════════════════════════")
    print("  WanderCheap — Admin Account Setup   ")
    print("══════════════════════════════════════\n")

    conn = sqlite3.connect(DB_PATH)

    # Check if admin already exists
    existing = conn.execute(
        "SELECT value FROM settings WHERE key = 'admin_username'"
    ).fetchone()

    if existing:
        print(f"⚠  Admin account already exists: '{existing[0]}'")
        reset = input("   Reset it? (y/N): ").strip().lower()
        if reset != 'y':
            print("Cancelled.")
            conn.close()
            return

    # Get credentials
    while True:
        username = input("New admin username: ").strip().lower()
        if len(username) >= 3:
            break
        print("Username must be at least 3 characters.")

    while True:
        password = getpass.getpass("New admin password (hidden): ")
        if len(password) >= 8:
            break
        print("Password must be at least 8 characters.")

    confirm = getpass.getpass("Confirm password: ")
    if password != confirm:
        print("❌  Passwords do not match. Run the script again.")
        conn.close()
        return

    # Hash + store
    salt    = secrets.token_hex(16)
    pw_hash = hashlib.sha256(f"{salt}{password}{salt}".encode()).hexdigest()

    for key, val in [
        ('admin_username',      username),
        ('admin_password_hash', pw_hash),
        ('admin_salt',          salt),
        ('admin_last_login',    ''),
    ]:
        conn.execute(
            "INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)",
            (key, val)
        )

    conn.commit()
    conn.close()

    print(f"\n✅  Admin account created!")
    print(f"   Username : {username}")
    print(f"   Password : {'*' * len(password)}")
    print(f"\n   Login at : http://localhost:5000/admin")
    print(f"   (or your deployed URL + /admin)\n")


if __name__ == '__main__':
    setup_admin()
