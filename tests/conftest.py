"""Tests run on a temporary database: data/hourouf.db is never touched."""

import os
import shutil
import tempfile
from pathlib import Path

_folder = tempfile.TemporaryDirectory(prefix="hourouf-tests-")
os.environ["HOUROUF_DB"] = str(Path(_folder.name) / "test.db")
os.environ["HOUROUF_LEADS"] = str(Path(_folder.name) / "leads")
os.environ["HOUROUF_FEATURES"] = str(Path(_folder.name) / "features")
os.environ["HOUROUF_GRAPHS"] = str(Path(_folder.name) / "graphs")

import pytest

from backend import db
from backend.corpus import importer


@pytest.fixture(scope="session", autouse=True)
def corpus_in_db():
    db.LEADS_DIR.mkdir()
    db.FEATURES_DIR.mkdir()
    for file in (db.ROOT / "features").glob("[a-z]*.py"):
        shutil.copy(file, db.FEATURES_DIR)
    importer.migrate()
    with db.open_session() as s, s.begin():
        importer.import_corpus(s)


@pytest.fixture
def session():
    with db.open_session() as s:
        yield s


@pytest.fixture
def write_lead():
    def write(slug: str, body: str, parameters: str = "{}"):
        (db.LEADS_DIR / f"{slug}.py").write_text(
            "from backend.formats import *\n"
            f"LEAD = Lead(title='{slug}', hypothesis='h', family='test', origin='claude',"
            f" parameters={parameters})\n"
            f"def compute(corpus, parameters):\n    {body}\n",
            encoding="utf-8",
        )

    return write
