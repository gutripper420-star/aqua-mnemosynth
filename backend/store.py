"""Database access: Postgres when DATABASE_URL is set, otherwise a local SQLite file.

The Postgres schema comes from supabase/migrations; SQLite creates its own tables.
Queries use `?` placeholders and the {ledger}/{users} table names on both.
"""
import os
import sqlite3

import psycopg

DUPLICATE = (sqlite3.IntegrityError, psycopg.errors.UniqueViolation)
APPEND_LOCK = 7296650  # arbitrary advisory-lock key shared by all ledger writers


def db_path() -> str:
    return os.environ.get("EVIDENCE_DB_PATH", "evidence.db")


class Store:
    def __init__(self):
        url = os.environ.get("DATABASE_URL")
        self.postgres = bool(url)
        if self.postgres:
            # prepare_threshold=None: Supabase's transaction pooler lacks prepared statements
            self.conn = psycopg.connect(
                url, autocommit=True, prepare_threshold=None, connect_timeout=10
            )
        else:
            self.conn = sqlite3.connect(db_path(), isolation_level=None)
            self._create_sqlite_tables()

    def execute(self, sql: str, params: tuple = ()):
        schema = "mnemosyne." if self.postgres else ""
        sql = sql.format(ledger=f"{schema}ledger", users=f"{schema}users")
        if self.postgres:
            sql = sql.replace("?", "%s")
        return self.conn.execute(sql, params)

    def begin_append(self) -> None:
        """Start a transaction that is the only ledger writer until it ends."""
        if self.postgres:
            self.conn.execute("BEGIN")
            self.conn.execute("SELECT pg_advisory_xact_lock(%s)", (APPEND_LOCK,))
        else:
            self.conn.execute("BEGIN IMMEDIATE")

    def close(self) -> None:
        self.conn.close()

    def _create_sqlite_tables(self) -> None:
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS ledger ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, case_id TEXT NOT NULL, filename TEXT NOT NULL, "
            "sha256 TEXT NOT NULL, actor TEXT NOT NULL, created_at TEXT NOT NULL, "
            "prev_hash TEXT NOT NULL, entry_hash TEXT NOT NULL)"
        )
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS users ("
            "username TEXT PRIMARY KEY, role TEXT NOT NULL, salt TEXT NOT NULL, pw_hash TEXT NOT NULL)"
        )
        for op in ("UPDATE", "DELETE"):
            self.conn.execute(
                f"CREATE TRIGGER IF NOT EXISTS ledger_no_{op.lower()} BEFORE {op} ON ledger "
                "BEGIN SELECT RAISE(ABORT, 'ledger is append-only'); END"
            )
