"""Boucle du worker : `python -m backend.worker`.

Surveille pistes/ et calcule, une par une, les exécutions en attente.
"""

import subprocess
import sys
import time

from sqlalchemy import select, update

from backend import base, chargement
from backend.corpus.acces import empreinte
from backend.modeles import Execution, maintenant
from backend.worker import verrou

PAUSE = 0.5  # secondes entre deux lectures de la file
DUREE_MAX = 3600  # secondes par exécution


def version_code() -> str | None:
    """Commit courant, suivi de « + » si le code calculé contient des modifications non commitées."""

    def git(*arguments):
        return subprocess.run(
            ["git", *arguments], cwd=base.RACINE, capture_output=True, text=True, check=True
        ).stdout.strip()

    try:
        return git("rev-parse", "HEAD") + (
            "+" if git("status", "--porcelain", "--", "backend", "pistes") else ""
        )
    except (OSError, subprocess.CalledProcessError):
        return None


def finir_en_erreur(message: str, *conditions) -> int:
    with base.ouvrir_session() as session, session.begin():
        return session.execute(
            update(Execution)
            .where(Execution.etat == "en_cours", *conditions)
            .values(etat="erreur", erreur=message, fin=maintenant())
        ).rowcount


def prendre() -> int | None:
    """Passe la plus ancienne demande à « en_cours »."""
    with base.ouvrir_session() as session, session.begin():
        suivante = (
            select(Execution.id)
            .where(Execution.etat == "en_attente")
            .order_by(Execution.id)
            .limit(1)
            .scalar_subquery()
        )
        if session.scalar(select(suivante)) is None:
            return None
        return session.scalar(
            update(Execution)
            .where(Execution.id == suivante)
            .values(
                etat="en_cours",
                debut=maintenant(),
                commit_git=version_code(),
                empreinte_corpus=empreinte(session),
            )
            .returning(Execution.id)
        )


def calculer(execution_id: int) -> None:
    debut = time.monotonic()
    message = "Le calcul s'est arrêté sans donner de résultat"
    try:
        fini = subprocess.run(
            [sys.executable, "-m", "backend.worker.executer", str(execution_id)],
            cwd=base.RACINE,
            timeout=DUREE_MAX,
            check=False,
        )
        message += f" (code {fini.returncode})."
    except subprocess.TimeoutExpired:
        message = f"Calcul arrêté : plus de {DUREE_MAX} secondes."
    finir_en_erreur(message, Execution.id == execution_id)
    with base.ouvrir_session() as session:
        execution = session.get_one(Execution, execution_id)
        print(
            f"{execution.piste.slug} #{execution_id} : {execution.etat}"
            f" ({time.monotonic() - debut:.1f} s)",
            flush=True,
        )


def boucle() -> None:
    dates: dict[str, float] = {}
    while True:
        actuelles = {f.stem: f.stat().st_mtime for f in chargement.fichiers()}
        modifiees = [slug for slug, date in actuelles.items() if dates.get(slug) != date]
        dates = actuelles
        if modifiees:
            with base.ouvrir_session() as session, session.begin():
                erreurs = chargement.synchroniser_tout(session, modifiees)
            for slug in modifiees:
                print(f"piste {slug} : {erreurs.get(slug, 'chargée')}", flush=True)
        if (execution_id := prendre()) is None:
            time.sleep(PAUSE)
        else:
            calculer(execution_id)


if __name__ == "__main__":
    with verrou.tenir():
        if n := finir_en_erreur("Calcul interrompu : le worker s'est arrêté."):
            print(f"{n} exécution(s) interrompue(s) marquée(s) en erreur")
        print("Worker prêt", flush=True)
        try:
            boucle()
        except KeyboardInterrupt:
            print("Worker arrêté")
