import os
from pathlib import Path

import psycopg

SCHEMA = Path(__file__).resolve().parent.parent / "sql" / "schema.sql"


def connect(dsn=None):
    return psycopg.connect(dsn or os.environ.get("CELLBASE_DSN", "dbname=cellbase"))


def create_schema(conn):
    with conn.transaction():
        conn.execute(SCHEMA.read_text())
