"""Connexion à la base et chemins du projet."""

import json
import os
from pathlib import Path

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session

RACINE = Path(__file__).resolve().parent.parent
SOURCES = RACINE / "sources"
DOSSIER_PISTES = Path(os.environ.get("HOUROUF_PISTES", RACINE / "pistes"))
FICHIER_BASE = Path(os.environ.get("HOUROUF_DB", RACINE / "data" / "hourouf.db"))


def creer_moteur(fichier: Path = FICHIER_BASE) -> Engine:
    fichier.parent.mkdir(parents=True, exist_ok=True)
    moteur = create_engine(
        f"sqlite:///{fichier}",
        json_serializer=lambda v: json.dumps(v, ensure_ascii=False, allow_nan=False),
    )

    @event.listens_for(moteur, "connect")
    def _reglages(connexion, _):
        curseur = connexion.cursor()
        curseur.execute("PRAGMA foreign_keys = ON")
        curseur.execute("PRAGMA journal_mode = WAL")  # lire pendant que le worker écrit
        curseur.execute("PRAGMA busy_timeout = 10000")
        curseur.close()

    return moteur


moteur = creer_moteur()


def ouvrir_session() -> Session:
    return Session(moteur)
