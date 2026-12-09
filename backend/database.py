import sqlite3
import os
import re
import time
from datetime import datetime, timezone
from backend.crypto_utils import hash_password, generate_token, generate_app_secret, generate_owner_id, generate_license_key

try:
    import psycopg2
    from psycopg2 import extras
except ImportError:
    psycopg2 = None
    extras = None


DB_PATH = os.environ.get("sumx_auth_DB", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sumx_auth.db"))


def get_database_url():
    """Return normalized PostgreSQL connection URL if set in environment, else None."""
    url = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL") or os.environ.get("sumx_auth_PG")
    if not url:
        return None
    url = url.strip()
    # Normalize postgres:// to postgresql:// for compatibility with psycopg2
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    return url


def is_postgres():
    """Check if PostgreSQL is configured."""
    return bool(get_database_url())


def translate_sql_for_pg(sql):
    """
    Translate SQLite SQL dialect to PostgreSQL:
    1. Ignore PRAGMA commands.
    2. Handle COLLATE NOCASE -> ILIKE.
    3. Translate '?' parameter placeholders to '%s' (ignoring string literals).
    """
    if sql.strip().upper().startswith("PRAGMA"):
        return None

    # Handle 'col = ? COLLATE NOCASE' -> 'col ILIKE ?'
    sql = re.sub(r'(\b\w+\b)\s*=\s*\?\s*COLLATE\s+NOCASE', r'\1 ILIKE ?', sql, flags=re.IGNORECASE)
    sql = re.sub(r'\s*COLLATE\s+NOCASE', '', sql, flags=re.IGNORECASE)

    # Translate '?' to '%s' outside quotes
    parts = []
    in_quote = False
    quote_char = None
    for char in sql:
        if char in ("'", '"'):
            if not in_quote:
                in_quote = True
                quote_char = char
            elif quote_char == char:
                in_quote = False
                quote_char = None
            parts.append(char)
        elif char == '?' and not in_quote:
            parts.append('%s')
        else:
            parts.append(char)
    return "".join(parts)


class PGCursorWrapper:
    """Wrapper around psycopg2 DictCursor to provide SQLite-like cursor API."""

    def __init__(self, raw_cursor):
        self.raw_cursor = raw_cursor
        self.lastrowid = None
        self._fetched_returning = None

    def execute(self, sql, params=None):
        translated = translate_sql_for_pg(sql)
        if translated is None:
            return self

        # Check if INSERT can use RETURNING id for lastrowid support
        is_insert = translated.strip().upper().startswith("INSERT INTO")
        has_returning = "RETURNING" in translated.upper()
        is_sessions = bool(re.search(r'INSERT\s+INTO\s+sessions\b', translated, re.IGNORECASE))

        if is_insert and not has_returning and not is_sessions:
            translated += " RETURNING id"
            if params is not None:
                self.raw_cursor.execute(translated, params)
            else:
                self.raw_cursor.execute(translated)
            try:
                row = self.raw_cursor.fetchone()
                self.lastrowid = row[0] if row else None
                self._fetched_returning = row
            except Exception:
                self.lastrowid = None
                self._fetched_returning = None
        else:
            if params is not None:
                self.raw_cursor.execute(translated, params)
            else:
                self.raw_cursor.execute(translated)
        return self

    def fetchone(self):
        if self._fetched_returning is not None:
            ret = self._fetched_returning
            self._fetched_returning = None
            return ret
        return self.raw_cursor.fetchone()

    def fetchall(self):
        return self.raw_cursor.fetchall()

    def fetchmany(self, size=None):
        if size is not None:
            return self.raw_cursor.fetchmany(size)
        return self.raw_cursor.fetchmany()

    @property
    def description(self):
        return self.raw_cursor.description

    @property
    def rowcount(self):
        return self.raw_cursor.rowcount

    def close(self):
        self.raw_cursor.close()

    def __iter__(self):
        return iter(self.raw_cursor)


class PGConnectionWrapper:
    """Wrapper around psycopg2 Connection to provide SQLite-like connection API."""

    def __init__(self, raw_conn):
        self.raw_conn = raw_conn
        self.row_factory = None

    def cursor(self):
        cur = self.raw_conn.cursor(cursor_factory=extras.DictCursor)
        return PGCursorWrapper(cur)

    def execute(self, sql, params=None):
        cur = self.cursor()
        cur.execute(sql, params)
        return cur

    def commit(self):
        self.raw_conn.commit()

    def rollback(self):
        self.raw_conn.rollback()

    def close(self):
        self.raw_conn.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type:
            self.rollback()
        else:
            self.commit()
        self.close()


def get_db_connection():
    """
    Get active database connection:
    - If DATABASE_URL is configured, connects to persistent PostgreSQL (Neon, Render Postgres, Supabase).
    - Otherwise, falls back to local SQLite (sumx_auth.db).
    """
    pg_url = get_database_url()
    if pg_url and psycopg2:
        try:
            raw_conn = psycopg2.connect(pg_url)
            return PGConnectionWrapper(raw_conn)
        except Exception as e:
            print(f"[Database Error] Failed to connect to PostgreSQL: {e}")
            print("[Database Warning] Falling back to local SQLite database.")

    # SQLite fallback
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def init_database():
    """Initialize database tables and create default administrator & demo app if not existing."""
    conn = get_db_connection()
    cursor = conn.cursor()

    if is_postgres():
        # PostgreSQL Table Definitions
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS apps (
            id SERIAL PRIMARY KEY,
            app_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            secret TEXT NOT NULL,
            version TEXT NOT NULL DEFAULT '1.0',
            status TEXT NOT NULL DEFAULT 'ONLINE',
            download_url TEXT DEFAULT '',
            hwid_lock INTEGER NOT NULL DEFAULT 1,
            webhook_url TEXT DEFAULT '',
            description TEXT DEFAULT '',
            created_by TEXT DEFAULT 'sumx',
            created_at BIGINT NOT NULL
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS admin_users (
            id SERIAL PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            plain_pass TEXT DEFAULT '',
            email TEXT DEFAULT '',
            role TEXT NOT NULL DEFAULT 'owner',
            plan TEXT NOT NULL DEFAULT 'developer',
            app_id TEXT DEFAULT '',
            allowed_levels TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'ACTIVE',
            balance REAL NOT NULL DEFAULT 0.0,
            token TEXT,
            created_at BIGINT NOT NULL
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS license_keys (
            id SERIAL PRIMARY KEY,
            app_id TEXT NOT NULL,
            key_code TEXT UNIQUE NOT NULL,
            level INTEGER NOT NULL DEFAULT 1,
            duration_days REAL NOT NULL DEFAULT 30,
            status TEXT NOT NULL DEFAULT 'UNUSED',
            used_by TEXT DEFAULT NULL,
            used_at BIGINT DEFAULT NULL,
            created_by TEXT DEFAULT 'admin',
            created_at BIGINT NOT NULL,
            notes TEXT DEFAULT '',
            FOREIGN KEY(app_id) REFERENCES apps(app_id) ON DELETE CASCADE
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            app_id TEXT NOT NULL,
            username TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            hwid TEXT DEFAULT '',
            level INTEGER NOT NULL DEFAULT 1,
            expiry_timestamp BIGINT NOT NULL DEFAULT -1,
            ip_address TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'ACTIVE',
            last_login BIGINT DEFAULT 0,
            created_at BIGINT NOT NULL,
            UNIQUE(app_id, username),
            FOREIGN KEY(app_id) REFERENCES apps(app_id) ON DELETE CASCADE
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            session_id TEXT PRIMARY KEY,
            app_id TEXT NOT NULL,
            user_id INTEGER,
            username TEXT,
            hwid TEXT,
            ip_address TEXT,
            encryption_key TEXT,
            created_at BIGINT NOT NULL,
            last_active BIGINT NOT NULL,
            valid INTEGER NOT NULL DEFAULT 1
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS variables (
            id SERIAL PRIMARY KEY,
            app_id TEXT NOT NULL,
            name TEXT NOT NULL,
            value TEXT NOT NULL,
            protected_level INTEGER NOT NULL DEFAULT 1,
            created_at BIGINT NOT NULL,
            UNIQUE(app_id, name),
            FOREIGN KEY(app_id) REFERENCES apps(app_id) ON DELETE CASCADE
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS files (
            id SERIAL PRIMARY KEY,
            app_id TEXT NOT NULL,
            file_id TEXT UNIQUE NOT NULL,
            file_name TEXT NOT NULL,
            file_path TEXT NOT NULL,
            file_size BIGINT NOT NULL DEFAULT 0,
            protected_level INTEGER NOT NULL DEFAULT 1,
            created_at BIGINT NOT NULL,
            FOREIGN KEY(app_id) REFERENCES apps(app_id) ON DELETE CASCADE
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_logs (
            id SERIAL PRIMARY KEY,
            app_id TEXT DEFAULT '',
            action TEXT NOT NULL,
            username TEXT DEFAULT '',
            ip_address TEXT DEFAULT '',
            details TEXT DEFAULT '',
            timestamp BIGINT NOT NULL
        )
        """)
        conn.commit()

    else:
        # SQLite Table Definitions
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS apps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            app_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            secret TEXT NOT NULL,
            version TEXT NOT NULL DEFAULT '1.0',
            status TEXT NOT NULL DEFAULT 'ONLINE',
            download_url TEXT DEFAULT '',
            hwid_lock INTEGER NOT NULL DEFAULT 1,
            webhook_url TEXT DEFAULT '',
            description TEXT DEFAULT '',
            created_at INTEGER NOT NULL
        )
        """)

        try:
            cursor.execute("ALTER TABLE apps ADD COLUMN description TEXT DEFAULT ''")
        except Exception:
            pass

        try:
            cursor.execute("ALTER TABLE apps ADD COLUMN created_by TEXT DEFAULT 'sumx'")
        except Exception:
            pass

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS admin_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            plain_pass TEXT DEFAULT '',
            email TEXT DEFAULT '',
            role TEXT NOT NULL DEFAULT 'owner',
            plan TEXT NOT NULL DEFAULT 'developer',
            app_id TEXT DEFAULT '',
            allowed_levels TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'ACTIVE',
            balance REAL NOT NULL DEFAULT 0.0,
            token TEXT,
            created_at INTEGER NOT NULL
        )
        """)

        for col_def in [
            ("plan", "TEXT NOT NULL DEFAULT 'developer'"),
            ("plain_pass", "TEXT DEFAULT ''"),
            ("email", "TEXT DEFAULT ''"),
            ("app_id", "TEXT DEFAULT ''"),
            ("allowed_levels", "TEXT DEFAULT ''"),
            ("status", "TEXT NOT NULL DEFAULT 'ACTIVE'")
        ]:
            try:
                cursor.execute(f"ALTER TABLE admin_users ADD COLUMN {col_def[0]} {col_def[1]}")
            except Exception:
                pass

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS license_keys (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            app_id TEXT NOT NULL,
            key_code TEXT UNIQUE NOT NULL,
            level INTEGER NOT NULL DEFAULT 1,
            duration_days REAL NOT NULL DEFAULT 30,
            status TEXT NOT NULL DEFAULT 'UNUSED',
            used_by TEXT DEFAULT NULL,
            used_at INTEGER DEFAULT NULL,
            created_by TEXT DEFAULT 'admin',
            created_at INTEGER NOT NULL,
            notes TEXT DEFAULT '',
            FOREIGN KEY(app_id) REFERENCES apps(app_id) ON DELETE CASCADE
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            app_id TEXT NOT NULL,
            username TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            hwid TEXT DEFAULT '',
            level INTEGER NOT NULL DEFAULT 1,
            expiry_timestamp INTEGER NOT NULL DEFAULT -1,
            ip_address TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'ACTIVE',
            last_login INTEGER DEFAULT 0,
            created_at INTEGER NOT NULL,
            UNIQUE(app_id, username),
            FOREIGN KEY(app_id) REFERENCES apps(app_id) ON DELETE CASCADE
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            session_id TEXT PRIMARY KEY,
            app_id TEXT NOT NULL,
            user_id INTEGER,
            username TEXT,
            hwid TEXT,
            ip_address TEXT,
            encryption_key TEXT,
            created_at INTEGER NOT NULL,
            last_active INTEGER NOT NULL,
            valid INTEGER NOT NULL DEFAULT 1
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS variables (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            app_id TEXT NOT NULL,
            name TEXT NOT NULL,
            value TEXT NOT NULL,
            protected_level INTEGER NOT NULL DEFAULT 1,
            created_at INTEGER NOT NULL,
            UNIQUE(app_id, name),
            FOREIGN KEY(app_id) REFERENCES apps(app_id) ON DELETE CASCADE
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            app_id TEXT NOT NULL,
            file_id TEXT UNIQUE NOT NULL,
            file_name TEXT NOT NULL,
            file_path TEXT NOT NULL,
            file_size INTEGER NOT NULL DEFAULT 0,
            protected_level INTEGER NOT NULL DEFAULT 1,
            created_at INTEGER NOT NULL,
            FOREIGN KEY(app_id) REFERENCES apps(app_id) ON DELETE CASCADE
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            app_id TEXT DEFAULT '',
            action TEXT NOT NULL,
            username TEXT DEFAULT '',
            ip_address TEXT DEFAULT '',
            details TEXT DEFAULT '',
            timestamp INTEGER NOT NULL
        )
        """)
        conn.commit()

    now_ts = int(datetime.now(timezone.utc).timestamp())

    # Master Owner account: email + password come from backend/config.py (personal use).
    # Applied on every start, so editing config.py and restarting changes the login.
    try:
        from backend.config import get_owner_credentials
    except ImportError:
        from config import get_owner_credentials
    OWNER_EMAIL, OWNER_PASS = get_owner_credentials()
    owner_pwd_hash, owner_salt = hash_password(OWNER_PASS)
    cursor.execute("SELECT id FROM admin_users WHERE LOWER(role) = 'owner' ORDER BY id ASC LIMIT 1")
    owner_row = cursor.fetchone()
    if owner_row:
        cursor.execute(
            "UPDATE admin_users SET username = ?, email = ?, password_hash = ?, salt = ?, "
            "plain_pass = '', role = 'owner', plan = 'owner' WHERE id = ?",
            (OWNER_EMAIL, OWNER_EMAIL, owner_pwd_hash, owner_salt, owner_row["id"])
        )
    else:
        cursor.execute("""
        INSERT INTO admin_users (username, password_hash, salt, plain_pass, email, role, plan, balance, token, created_at)
        VALUES (?, ?, ?, '', ?, 'owner', 'owner', 1000.0, ?, ?)
        """, (OWNER_EMAIL, owner_pwd_hash, owner_salt, OWNER_EMAIL, generate_token(32), now_ts))

    # Ensure plain_pass is ALWAYS wiped (defense in depth)
    cursor.execute("UPDATE admin_users SET plain_pass = '' WHERE plain_pass IS NOT NULL AND plain_pass != ''")

    # Seed Demo App if none exists
    cursor.execute("SELECT COUNT(*) FROM apps")
    app_count = cursor.fetchone()[0]
    if app_count == 0:
        app_id = "32CUFGiBFU"
        app_secret = generate_app_secret(32)
        cursor.execute("""
        INSERT INTO apps (app_id, name, secret, version, status, download_url, hwid_lock, created_at)
        VALUES (?, ?, ?, '1.0', 'ONLINE', 'http://127.0.0.1:5000/releases', 1, ?)
        """, (app_id, "PANEL", app_secret, now_ts))

        # Log system initialized
        cursor.execute("""
        INSERT INTO audit_logs (app_id, action, username, ip_address, details, timestamp)
        VALUES (?, 'SYSTEM_INIT', 'admin', '127.0.0.1', 'SUM X initialized with clean configuration.', ?)
        """, (app_id, now_ts))

    conn.commit()

    # Auto-Restore from persistent storage and sync state
    try:
        from backend.storage_manager import restore_from_storage, sync_all_to_storage
    except ImportError:
        from storage_manager import restore_from_storage, sync_all_to_storage

    try:
        restore_from_storage(conn)
        sync_all_to_storage(conn)
    except Exception as e:
        print(f"[Storage Init Warning] {e}")

    conn.close()


def log_event(app_id: str, action: str, username: str, ip: str, details: str):
    """Utility to record security/audit event into database."""
    try:
        conn = get_db_connection()
        now_ts = int(datetime.now(timezone.utc).timestamp())
        conn.execute("""
        INSERT INTO audit_logs (app_id, action, username, ip_address, details, timestamp)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (app_id, action, username, ip, details, now_ts))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[Log Error] {e}")

