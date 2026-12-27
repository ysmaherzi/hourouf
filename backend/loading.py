"""Reads the files in leads/ and updates the lead table."""

import importlib.util
import re
from pathlib import Path
from types import ModuleType

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend import db, models
from backend.formats import Lead

SLUG = re.compile(r"[a-z0-9][a-z0-9_]*")


def lead_files() -> list[Path]:
    """Files whose name starts with _ are ignored."""
    return sorted(f for f in db.LEADS_DIR.glob("*.py") if SLUG.fullmatch(f.stem))


def load(slug: str) -> ModuleType:
    file = db.LEADS_DIR / f"{slug}.py"
    if not SLUG.fullmatch(slug) or not file.exists():
        raise FileNotFoundError(f"no file leads/{slug}.py")
    spec = importlib.util.spec_from_file_location(f"leads.{slug}", file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not isinstance(getattr(module, "LEAD", None), Lead):
        raise TypeError(f"leads/{slug}.py must define LEAD = Lead(...)")
    if not callable(getattr(module, "compute", None)):
        raise TypeError(f"leads/{slug}.py must define compute(corpus, parameters)")
    return module


def sync(session: Session, slug: str) -> None:
    """The file is authoritative: title, status and conclusion are copied to the database."""
    declared: Lead = load(slug).LEAD
    lead = session.scalar(select(models.Lead).where(models.Lead.slug == slug))
    if lead is None:
        lead = models.Lead(slug=slug)
        session.add(lead)
    for name, value in declared.model_dump().items():
        setattr(lead, name, value)


def sync_all(session: Session, slugs: list[str] | None = None) -> dict[str, str]:
    """Returns errors by slug: a broken lead does not prevent the others from loading."""
    errors = {}
    for slug in slugs if slugs is not None else [f.stem for f in lead_files()]:
        try:
            sync(session, slug)
        except Exception as e:  # noqa: BLE001 — arbitrary lead code
            errors[slug] = f"{type(e).__name__}: {e}"
    session.flush()
    return errors
