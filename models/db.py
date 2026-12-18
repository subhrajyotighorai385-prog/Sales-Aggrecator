"""Small SQLite helper layer.

SQLite is used deliberately instead of a heavy ORM so the project remains easy to
read for a beginner-friendly academic submission.
"""
import sqlite3

from flask import current_app, g


SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    color TEXT NOT NULL DEFAULT '#22d3ee'
);

CREATE TABLE IF NOT EXISTS companies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'Custom Company',
    contact TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE (user_id, name)
);

CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    company_id INTEGER NOT NULL,
    transaction_ref TEXT NOT NULL,
    product_name TEXT NOT NULL,
    transaction_date TEXT NOT NULL,
    sales_amount REAL NOT NULL CHECK (sales_amount >= 0),
    category_id INTEGER NOT NULL,
    payment_status TEXT NOT NULL DEFAULT 'Paid',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE,
    FOREIGN KEY (category_id) REFERENCES categories(id),
    UNIQUE (user_id, transaction_ref)
);

CREATE INDEX IF NOT EXISTS idx_transactions_user_date
    ON transactions(user_id, transaction_date);
CREATE INDEX IF NOT EXISTS idx_transactions_company
    ON transactions(company_id);
"""


DEFAULT_CATEGORIES = [
    ("Electronics", "#22d3ee"),
    ("Grocery", "#a3e635"),
    ("Fashion", "#f472b6"),
    ("Services", "#c4b5fd"),
    ("Software", "#818cf8"),
    ("Automotive", "#fb923c"),
    ("Food & Beverage", "#fbbf24"),
    ("Cloud", "#38bdf8"),
    ("General", "#94a3b8"),
]


def get_db():
    """Return one connection per request and close it automatically later."""
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE"], detect_types=sqlite3.PARSE_DECLTYPES
        )
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.executescript(SCHEMA)
    for name, color in DEFAULT_CATEGORIES:
        db.execute(
            "INSERT OR IGNORE INTO categories(name, color) VALUES (?, ?)",
            (name, color),
        )
    db.commit()


def init_app(app):
    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db()
