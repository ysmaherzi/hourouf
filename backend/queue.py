"""Adds a computation request to the queue (the run table)."""

import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.corpus.access import DEFAULT_CONVENTION
from backend.models import Convention, Lead, Run


class InvalidRequest(ValueError):
    pass


def _convert(name: str, value, default):
    """The value must have the type of the default declared by the lead."""
    if isinstance(default, float) and type(value) is int:
        return float(value)
    if type(value) is not type(default):
        raise InvalidRequest(f"paramètre « {name} » : {type(default).__name__} attendu")
    return value


def enqueue(
    session: Session, lead: Lead, parameters: dict | None = None, seed: int | None = None
) -> Run:
    parameters = dict(parameters or {})
    convention = parameters.pop("convention", DEFAULT_CONVENTION)
    if not session.scalar(select(Convention.id).where(Convention.code == convention)):
        raise InvalidRequest(f"convention inconnue : {convention}")
    if unknown := set(parameters) - set(lead.parameters):
        raise InvalidRequest(f"paramètres inconnus : {', '.join(sorted(unknown))}")
    complete = {
        name: _convert(name, parameters.get(name, default), default)
        for name, default in lead.parameters.items()
    }
    run = Run(
        lead=lead,
        parameters={"convention": convention, **complete},
        # Always stored, so that the exact same computation can be repeated.
        seed=seed if seed is not None else secrets.randbelow(2**31),
    )
    session.add(run)
    session.flush()
    return run
