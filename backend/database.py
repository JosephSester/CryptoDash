import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "cryptodash.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS holdings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            quantity REAL NOT NULL,
            avg_price REAL NOT NULL,
            purchased_at TEXT DEFAULT (datetime('now')),
            side TEXT DEFAULT 'long'
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            action TEXT NOT NULL,
            quantity REAL NOT NULL,
            price REAL NOT NULL,
            fee REAL DEFAULT 0,
            timestamp TEXT DEFAULT (datetime('now'))
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            action TEXT NOT NULL,
            order_type TEXT NOT NULL,
            quantity REAL NOT NULL,
            price REAL,
            stop_price REAL,
            status TEXT DEFAULT 'open',
            created_at TEXT DEFAULT (datetime('now'))
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS portfolio (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            cash REAL DEFAULT 10000.0
        )
    """)

    c.execute("INSERT OR IGNORE INTO portfolio (id, cash) VALUES (1, 10000.0)")

    c.execute("""
        CREATE TABLE IF NOT EXISTS bot_state (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            running INTEGER DEFAULT 0,
            mode TEXT DEFAULT 'triangle_breakout',
            max_positions INTEGER DEFAULT 5,
            risk_per_trade REAL DEFAULT 0.02,
            last_scan TEXT
        )
    """)

    c.execute("INSERT OR IGNORE INTO bot_state (id) VALUES (1)")

    c.execute("""
        CREATE TABLE IF NOT EXISTS triangle_signals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            timeframe TEXT NOT NULL,
            pattern TEXT NOT NULL,
            h1_bar INTEGER, h1_price REAL,
            h2_bar INTEGER, h2_price REAL,
            l1_bar INTEGER, l1_price REAL,
            l2_bar INTEGER, l2_price REAL,
            apex_angle REAL,
            apex_bar REAL,
            breakout_dir TEXT,
            breakout_price REAL,
            target_price REAL,
            stop_price REAL,
            status TEXT DEFAULT 'active',
            detected_at TEXT DEFAULT (datetime('now')),
            resolved_at TEXT
        )
    """)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Database initialized.")
