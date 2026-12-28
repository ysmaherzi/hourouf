"""Database connection and project paths."""

import json
import os
from pathlib import Path

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "sources"
LEADS_DIR = Path(os.environ.get("HOUROUF_LEADS", ROOT / "leads"))
FEATURES_DIR = Path(os.environ.get("HOUROUF_FEATURES", ROOT / "features"))
GRAPHS_DIR = Path(os.environ.get("HOUROUF_GRAPHS", ROOT / "graphs"))
DB_FILE = Path(os.environ.get("HOUROUF_DB", ROOT / "data" / "hourouf.db"))


def make_engine(file: Path = DB_FILE) -> Engine:
    file.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(
        f"sqlite:///{file}",
        json_serializer=lambda v: json.dumps(v, ensure_ascii=False, allow_nan=False),
    )

    @event.listens_for(engine, "connect")
    def _settings(connection, _):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        cursor.execute("PRAGMA journal_mode = WAL")  # read while the worker writes
        cursor.execute("PRAGMA busy_timeout = 10000")
        cursor.close()

    return engine


engine = make_engine()


def open_session() -> Session:
    return Session(engine)
