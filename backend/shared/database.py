"""Accès PostgreSQL via un pool de connexions (une connexion n'est plus ouverte par requête)."""
import threading
from contextlib import contextmanager
from pathlib import Path

from psycopg2.extras import RealDictCursor
from psycopg2.pool import ThreadedConnectionPool

from shared.config import DB_CONFIG, DB_POOL_MAX, DB_POOL_MIN

SCHEMA_FILE = Path(__file__).resolve().parents[1] / "db" / "schema.sql"

_pool = None
_lock = threading.Lock()


def get_pool() -> ThreadedConnectionPool:
    global _pool
    if _pool is None:
        with _lock:
            if _pool is None:
                _pool = ThreadedConnectionPool(
                    DB_POOL_MIN, DB_POOL_MAX, cursor_factory=RealDictCursor, **DB_CONFIG
                )
    return _pool


def close_pool() -> None:
    global _pool
    with _lock:
        if _pool is not None:
            _pool.closeall()
            _pool = None


@contextmanager
def transaction():
    """Fournit un curseur dans une transaction : commit si tout va bien, rollback sinon."""
    pool = get_pool()
    conn = pool.getconn()
    try:
        with conn.cursor() as cur:
            yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        pool.putconn(conn)


def execute_query(query: str, params=None, fetch_one: bool = False, fetch_all: bool = False):
    """Exécute une requête paramétrée dans sa propre transaction."""
    with transaction() as cur:
        cur.execute(query, params)
        if fetch_one:
            return cur.fetchone()
        if fetch_all:
            return cur.fetchall()
        return None


def ping() -> bool:
    try:
        execute_query("SELECT 1")
        return True
    except Exception:
        return False


def apply_schema() -> None:
    """Applique db/schema.sql. Le script est idempotent : sans effet sur une base déjà à jour."""
    sql = SCHEMA_FILE.read_text(encoding="utf-8")
    with transaction() as cur:
        cur.execute(sql)
