"""Tests sur une base temporaire : data/hourouf.db n'est jamais touchée."""

import os
import tempfile
from pathlib import Path

_dossier = tempfile.TemporaryDirectory(prefix="hourouf-tests-")
os.environ["HOUROUF_DB"] = str(Path(_dossier.name) / "test.db")
os.environ["HOUROUF_PISTES"] = str(Path(_dossier.name) / "pistes")

import pytest

from backend import base
from backend.corpus import importer


@pytest.fixture(scope="session", autouse=True)
def corpus_en_base():
    base.DOSSIER_PISTES.mkdir()
    importer.migrer()
    with base.ouvrir_session() as s, s.begin():
        importer.importer(s)


@pytest.fixture
def session():
    with base.ouvrir_session() as s:
        yield s


@pytest.fixture
def ecrire_piste():
    def ecrire(slug: str, corps: str, parametres: str = "{}"):
        (base.DOSSIER_PISTES / f"{slug}.py").write_text(
            "from backend.formats import *\n"
            f"PISTE = Piste(titre='{slug}', hypothese='h', famille='test', origine='claude',"
            f" parametres={parametres})\n"
            f"def calculer(corpus, parametres):\n    {corps}\n",
            encoding="utf-8",
        )

    return ecrire
