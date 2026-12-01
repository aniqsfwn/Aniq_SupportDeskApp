import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.conninfo import make_conninfo
from psycopg.rows import dict_row

BACKEND = Path(__file__).resolve().parent
ROOT = BACKEND.parent
load_dotenv(ROOT / ".env")


def conninfo() -> str:
    if not os.environ.get("DB_PASSWORD"):
        raise RuntimeError("DB_PASSWORD is not set in .env.")
    return make_conninfo(host=os.environ.get("DB_HOST", "127.0.0.1"), port=os.environ.get("DB_PORT", "5432"),
                         dbname=os.environ.get("DB_NAME", "supportdesk"), user=os.environ.get("DB_USER", "supportdesk"),
                         password=os.environ["DB_PASSWORD"], connect_timeout=5)


def connect():
    # All queries pass values separately (%s), never inside the SQL text.
    return psycopg.connect(conninfo(), row_factory=dict_row)


def create_tables() -> None:
    with connect() as conn:
        conn.execute((BACKEND / "schema.sql").read_text(encoding="utf-8"))
