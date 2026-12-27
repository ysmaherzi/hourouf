from backend.export import runs_to_draw
from backend.models import Lead, Run


def test_latest_run_of_each_set_of_parameters(session):
    lead = Lead(
        slug="drawn", title="t", hypothesis="h", family="test", origin="claude", parameters={"n": 1}
    )
    runs = [
        Run(lead=lead, state=state, parameters={"convention": "c", "n": n})
        for n, state in [(1, "done"), (1, "done"), (2, "done"), (2, "error")]
    ]
    session.add_all(runs)
    session.flush()
    expected = [runs[1].id, runs[2].id]
    drawn = [r["id"] for r in runs_to_draw(session) if r["slug"] == "drawn"]
    session.rollback()
    assert drawn == expected
