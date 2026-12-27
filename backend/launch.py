"""Launch leads from the terminal.

python -m backend.launch qaf_frequency          one lead
python -m backend.launch letter_permutation letter=ن seed=1
python -m backend.launch --all
"""

import json
import sys

from sqlalchemy import select

from backend import db, loading
from backend.models import Lead
from backend.queue import InvalidRequest, enqueue


def _value(text: str):
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return text


def main(arguments: list[str]) -> int:
    if not arguments:
        print(__doc__)
        return 1
    everything = arguments == ["--all"]
    slugs = [f.stem for f in loading.lead_files()] if everything else arguments[:1]
    parameters = {} if everything else dict(a.split("=", 1) for a in arguments[1:])
    parameters = {k: _value(v) for k, v in parameters.items()}
    seed = parameters.pop("seed", None)
    with db.open_session() as session, session.begin():
        errors = loading.sync_all(session, slugs)
        for slug, error in errors.items():
            print(f"{slug}: {error}", file=sys.stderr)
        for lead in session.scalars(
            select(Lead).where(Lead.slug.in_(set(slugs) - set(errors))).order_by(Lead.slug)
        ):
            try:
                run = enqueue(session, lead, parameters, seed)
            except InvalidRequest as e:
                print(f"{lead.slug}: {e}", file=sys.stderr)
                return 1
            print(f"{lead.slug}: run {run.id} pending")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
