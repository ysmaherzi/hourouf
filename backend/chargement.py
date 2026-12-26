"""Lecture des fichiers de pistes/ et mise à jour de la table piste."""

import importlib.util
import re
from pathlib import Path
from types import ModuleType

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend import base, modeles
from backend.formats import Piste

SLUG = re.compile(r"[a-z0-9][a-z0-9_]*")


def fichiers() -> list[Path]:
    """Les fichiers dont le nom commence par _ sont ignorés."""
    return sorted(f for f in base.DOSSIER_PISTES.glob("*.py") if SLUG.fullmatch(f.stem))


def charger(slug: str) -> ModuleType:
    fichier = base.DOSSIER_PISTES / f"{slug}.py"
    if not SLUG.fullmatch(slug) or not fichier.exists():
        raise FileNotFoundError(f"pas de fichier pistes/{slug}.py")
    spec = importlib.util.spec_from_file_location(f"pistes.{slug}", fichier)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not isinstance(getattr(module, "PISTE", None), Piste):
        raise TypeError(f"pistes/{slug}.py doit définir PISTE = Piste(...)")
    if not callable(getattr(module, "calculer", None)):
        raise TypeError(f"pistes/{slug}.py doit définir calculer(corpus, parametres)")
    return module


def synchroniser(session: Session, slug: str) -> None:
    """Le fichier fait foi : titre, statut et conclusion sont recopiés en base."""
    declaration: Piste = charger(slug).PISTE
    piste = session.scalar(select(modeles.Piste).where(modeles.Piste.slug == slug))
    if piste is None:
        piste = modeles.Piste(slug=slug)
        session.add(piste)
    for champ, valeur in declaration.model_dump().items():
        setattr(piste, champ, valeur)


def synchroniser_tout(session: Session, slugs: list[str] | None = None) -> dict[str, str]:
    """Renvoie les erreurs par slug : une piste cassée n'empêche pas de charger les autres."""
    erreurs = {}
    for slug in slugs if slugs is not None else [f.stem for f in fichiers()]:
        try:
            synchroniser(session, slug)
        except Exception as e:  # noqa: BLE001 — code de piste quelconque
            erreurs[slug] = f"{type(e).__name__} : {e}"
    session.flush()
    return erreurs
