"""
WanderCheap — Database Initialisation
Run once: python database/init_db.py
"""
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'wandercheap.db')
SCHEMA  = os.path.join(os.path.dirname(__file__), 'schema.sql')
SEED    = os.path.join(os.path.dirname(__file__), 'seed.sql')


def init_db(reset=False):
    if reset and os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print("⚠  Existing database removed.")

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    print("📦 Applying schema…")
    with open(SCHEMA, encoding='utf-8') as f:
        conn.executescript(f.read())

    print("🌱 Seeding data…")
    with open(SEED, encoding='utf-8') as f:
        conn.executescript(f.read())

    conn.commit()
    conn.close()

    size_kb = os.path.getsize(DB_PATH) / 1024
    print(f"✅ Database ready → {DB_PATH}  ({size_kb:.1f} KB)")

    # Quick verification
    conn = sqlite3.connect(DB_PATH)
    for table in ['posts', 'destinations', 'gear_items', 'settings']:
        count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"   {table:<20} {count} rows")
    conn.close()


if __name__ == '__main__':
    import sys
    reset = '--reset' in sys.argv
    init_db(reset=reset)
