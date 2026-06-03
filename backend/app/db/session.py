import os
import re
from pathlib import Path
from typing import Generator

import psycopg2
from psycopg2.extensions import connection as PsycopgConnection

# Prefer UTF-8 with PostgreSQL on Windows.
os.environ.setdefault("PGCLIENTENCODING", "UTF8")

from app.core.config import settings


def connection_dsn() -> str:
    return settings.database_url.strip()


def connect_db() -> PsycopgConnection:
    return psycopg2.connect(dsn=connection_dsn())


def get_db() -> Generator[PsycopgConnection, None, None]:
    conn = connect_db()
    try:
        yield conn
    finally:
        conn.rollback()
        conn.close()


def schema_sql_path() -> Path:
    return Path(__file__).resolve().parent.parent.parent / "alembic" / "versions" / "0001_init_tables.sql"


def run_schema_sql(conn: PsycopgConnection) -> None:
    path = schema_sql_path()
    sql = path.read_text(encoding="utf-8")
    # Strip line comments starting with --
    lines = [ln for ln in sql.splitlines() if not ln.strip().startswith("--")]
    cleaned = "\n".join(lines).replace("\r\n", "\n")
    statements = [s.strip() for s in re.split(r";\s*\n", cleaned) if s.strip()]
    with conn.cursor() as cur:
        for stmt in statements:
            cur.execute(stmt + ";")
    conn.commit()


def ensure_schema(conn: PsycopgConnection) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT EXISTS (
                SELECT FROM information_schema.tables
                WHERE table_schema = 'public' AND table_name = 'users'
            )
            """
        )
        row = cur.fetchone()
        exists = row[0] if row else False
    if not exists:
        run_schema_sql(conn)
