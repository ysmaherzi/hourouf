"""Computes a run already claimed by the worker: `python -m backend.worker.execute <id>`.

Started in a separate process, so that the lead code is reread every time and a
crash does not stop the worker.
"""

import sys
import traceback

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend import db, loading
from backend.corpus.access import Corpus
from backend.formats import Output
from backend.models import Chart, Convention, Measure, Result, Run, now


def _save(session: Session, run: Run, output: Output, convention: str) -> None:
    ids = dict(session.execute(select(Convention.code, Convention.id)).all())
    for m in output.measures:
        code = m.convention or convention
        if code not in ids:
            raise ValueError(f"mesure « {m.name} » : convention inconnue {code}")
        run.measures.append(
            Measure(name=m.name, value=m.value, unit=m.unit, convention_id=ids[code])
        )
    for r in output.results:
        run.results.append(
            Result(
                name=r.name,
                format=r.format,
                data=r.data.model_dump(),
                charts=[
                    Chart(
                        type=c.type,
                        title=c.title,
                        options=c.options.model_dump(exclude_defaults=True),
                        rank=rank,
                    )
                    for rank, c in enumerate(r.charts)
                ],
            )
        )


def execute(session: Session, run_id: int) -> str:
    run = session.get_one(Run, run_id)
    try:
        parameters = dict(run.parameters)
        corpus = Corpus(session, parameters.pop("convention", None), run.seed)
        output = loading.load(run.lead.slug).compute(corpus, parameters)
        if not isinstance(output, Output):
            raise TypeError(f"compute must return an Output, not {type(output).__name__}")
        _save(session, run, output, corpus.convention)
        run.state = "done"
        run.finished_at = now()
        session.commit()
    except Exception:  # noqa: BLE001 — arbitrary lead code
        session.rollback()  # no partial result
        run = session.get_one(Run, run_id)
        run.state, run.error = "error", traceback.format_exc()
        run.finished_at = now()
        session.commit()
    return run.state


if __name__ == "__main__":
    with db.open_session() as session:
        execute(session, int(sys.argv[1]))
