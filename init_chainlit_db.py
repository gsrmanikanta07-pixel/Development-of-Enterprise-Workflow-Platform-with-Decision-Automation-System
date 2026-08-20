"""
Creates chainlit.db with the schema SQLAlchemyDataLayer expects
(users, threads, steps, elements, feedbacks tables). Chainlit does
NOT auto-create this schema at startup - it must exist before the
app runs.

This is a SQLite-adapted version of the official Postgres schema
published at https://docs.chainlit.io/data-layers/sqlalchemy
(UUID -> TEXT, JSONB -> TEXT, TEXT[] -> TEXT storing JSON arrays,
BOOLEAN -> INTEGER, since SQLite has no native types for these).

Can be run standalone:
    python init_chainlit_db.py

Or imported and called automatically at app startup (see app.py,
which calls ensure_chainlit_schema() on every run so this schema
is self-healing and never depends on someone remembering to run
this file manually - safe to call every time since it only uses
CREATE TABLE IF NOT EXISTS, never drops/overwrites existing data.
"""

import sqlite3
import os

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    "id" TEXT PRIMARY KEY,
    "identifier" TEXT NOT NULL UNIQUE,
    "metadata" TEXT NOT NULL,
    "createdAt" TEXT
);

CREATE TABLE IF NOT EXISTS threads (
    "id" TEXT PRIMARY KEY,
    "createdAt" TEXT,
    "name" TEXT,
    "userId" TEXT,
    "userIdentifier" TEXT,
    "tags" TEXT,
    "metadata" TEXT,
    FOREIGN KEY ("userId") REFERENCES users("id") ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS steps (
    "id" TEXT PRIMARY KEY,
    "name" TEXT NOT NULL,
    "type" TEXT NOT NULL,
    "threadId" TEXT NOT NULL,
    "parentId" TEXT,
    "streaming" INTEGER NOT NULL,
    "waitForAnswer" INTEGER,
    "isError" INTEGER,
    "metadata" TEXT,
    "tags" TEXT,
    "input" TEXT,
    "output" TEXT,
    "createdAt" TEXT,
    "command" TEXT,
    "start" TEXT,
    "end" TEXT,
    "generation" TEXT,
    "showInput" TEXT,
    "language" TEXT,
    "indent" INTEGER,
    "defaultOpen" INTEGER,
    "autoCollapse" INTEGER,
    "modes" TEXT,
    "disableFeedback" INTEGER,
    FOREIGN KEY ("threadId") REFERENCES threads("id") ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS elements (
    "id" TEXT PRIMARY KEY,
    "threadId" TEXT,
    "type" TEXT,
    "url" TEXT,
    "chainlitKey" TEXT,
    "name" TEXT NOT NULL,
    "display" TEXT,
    "objectKey" TEXT,
    "size" TEXT,
    "page" INTEGER,
    "language" TEXT,
    "forId" TEXT,
    "mime" TEXT,
    "props" TEXT,
    FOREIGN KEY ("threadId") REFERENCES threads("id") ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS feedbacks (
    "id" TEXT PRIMARY KEY,
    "forId" TEXT NOT NULL,
    "threadId" TEXT NOT NULL,
    "value" INTEGER NOT NULL,
    "comment" TEXT,
    FOREIGN KEY ("threadId") REFERENCES threads("id") ON DELETE CASCADE
);
"""


# Columns that newer Chainlit versions expect but this schema
# (adapted from Chainlit's published docs) didn't originally
# include - the docs and the actual installed package can drift.
# CREATE TABLE IF NOT EXISTS only helps fresh databases; existing
# ones need these added via ALTER TABLE. Add to this list if a
# future Chainlit upgrade reports another "no such column" error.
COLUMN_MIGRATIONS = {
    "steps": [
        ("autoCollapse", "INTEGER"),
    ],
}


def _apply_column_migrations(conn):
    """Adds any missing columns to already-existing tables. Safe to
    call every startup - skips columns that already exist."""
    cursor = conn.cursor()
    for table, columns in COLUMN_MIGRATIONS.items():
        cursor.execute(f'PRAGMA table_info("{table}")')
        existing_columns = {row[1] for row in cursor.fetchall()}
        for col_name, col_type in columns:
            if col_name not in existing_columns:
                try:
                    cursor.execute(f'ALTER TABLE "{table}" ADD COLUMN "{col_name}" {col_type}')
                except sqlite3.OperationalError:
                    # Table doesn't exist yet on a brand-new db (the
                    # CREATE TABLE above already includes the column
                    # in that case) - safe to ignore.
                    pass
    conn.commit()


def ensure_chainlit_schema(db_path: str = None) -> str:
    """
    Creates chainlit.db (if missing), ensures all required tables
    exist, and migrates any already-existing tables that are
    missing newer columns. Safe to call on every app startup -
    never drops or overwrites existing data.
    """
    if db_path is None:
        db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chainlit.db")

    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(SCHEMA)
        conn.commit()
        _apply_column_migrations(conn)
    finally:
        conn.close()

    return db_path


if __name__ == "__main__":
    resolved_path = ensure_chainlit_schema()
    print(f"chainlit.db schema ready at: {resolved_path}")
    conn = sqlite3.connect(resolved_path)
    tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    conn.close()
    print("Tables:", [t[0] for t in tables])
