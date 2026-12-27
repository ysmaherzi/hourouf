"""Runs to draw as images, as JSON on the standard output: `python -m backend.export`.

One run per lead and set of parameters: the latest completed one. See frontend/scripts/images.mjs.
"""

import json
import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend import db
from backend.api import read_run
from backend.models import Lead, Run


def runs_to_draw(session: Session) -> list[dict]:
    kept: dict[tuple, dict] = {}
    query = select(Run, Lead).join(Lead).where(Run.state == "done").order_by(Lead.slug, Run.id)
    for run, lead in session.execute(query):
        # A parameter equal to the lead's default is not a different request.
        chosen = {k: v for k, v in run.parameters.items() if lead.parameters.get(k) != v}
        kept[lead.slug, json.dumps(chosen, sort_keys=True)] = {
            "id": run.id,
            "slug": lead.slug,
            "title": lead.title,
            "family": lead.family,
        }
    return [r | {"run": read_run(r["id"], session).model_dump(mode="json")} for r in kept.values()]


if __name__ == "__main__":
    with db.open_session() as session:
        json.dump(runs_to_draw(session), sys.stdout, ensure_ascii=False)
