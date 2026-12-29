import shutil

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from backend import db, loading
from backend.api import app
from backend.models import Run
from backend.worker import __main__ as worker
from backend.worker import lock

client = TestClient(app)
GOOD = "return Output(measures=[Measure('m', corpus.rng.random())], results=[Series('s', x=[1], y=[2])])"


def load(*slugs):
    with db.open_session() as s, s.begin():
        return loading.sync_all(s, list(slugs))


def launch(slug, **body):
    response = client.post(f"/api/leads/{slug}/runs", json=body)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def drain():
    while (id_ := worker.claim()) is not None:
        worker.compute(id_)


def read(id_):
    return client.get(f"/api/runs/{id_}").json()


def test_full_cycle_and_seed(write_lead):
    write_lead("good", GOOD)
    assert load("good") == {}
    a, b, c = (launch("good", seed=s) for s in (1, 1, 2))
    assert read(a)["state"] == "pending"
    drain()
    a, b, c = read(a), read(b), read(c)
    assert a["state"] == "done"
    assert a["started_at"] and a["finished_at"] and a["corpus_fingerprint"]
    assert a["measures"][0]["value"] == b["measures"][0]["value"] != c["measures"][0]["value"]
    assert a["measures"][0]["convention"] == a["parameters"]["convention"]
    assert a["results"][0]["data"]["series"] == [{"name": "s", "y": [2]}]
    assert len(client.get("/api/leads/good").json()["runs"]) == 3
    rows = client.get("/api/measures/m").json()
    assert [row["latest"] for row in rows] == [True, False, False]


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ("raise RuntimeError('broken')", "broken"),
        ("return 3", "Output"),
        ("import os; os._exit(7)", "code 7"),
        ("return Output(measures=[Measure('m', 1, convention='x')])", "convention inconnue"),
    ],
)
def test_failure_is_kept_in_history(write_lead, body, message):
    write_lead("bad", body)
    load("bad")
    id_ = launch("bad")
    drain()
    run = read(id_)
    assert run["state"] == "error"
    assert message in run["error"]
    assert run["measures"] == []
    assert run["results"] == []


def test_unreadable_lead_does_not_block_others(write_lead):
    write_lead("ok", GOOD)
    (db.LEADS_DIR / "unreadable.py").write_text("def", encoding="utf-8")
    assert list(load("unreadable", "ok")) == ["unreadable"]
    assert client.get("/api/leads/ok").status_code == 200


def test_parameters_are_checked(write_lead):
    write_lead("tunable", GOOD, "{'n': 3, 'f': 0.5}")
    load("tunable")
    for wrong in ({"n": "3"}, {"n": True}, {"z": 1}, {"convention": "x"}):
        r = client.post("/api/leads/tunable/runs", json={"parameters": wrong})
        assert r.status_code == 422, wrong
    run = read(launch("tunable", parameters={"f": 1}))
    assert (run["parameters"]["n"], run["parameters"]["f"]) == (3, 1.0)
    drain()


def test_interrupted_run(write_lead):
    write_lead("good", GOOD)
    load("good")
    id_ = launch("good")
    assert worker.claim() == id_
    assert worker.fail_running("interrupted") == 1
    assert read(id_)["error"] == "interrupted"


def test_lock():
    assert not lock.worker_active()
    with lock.hold():
        assert lock.worker_active()
        with pytest.raises(SystemExit), lock.hold():
            pass
    assert not lock.worker_active()


def test_corpus_api():
    page = client.get("/api/corpus/50", params={"letters": "ق"}).json()
    assert page["surah"]["opening"] == "ق"
    assert sum(len(v["highlights"]) for v in page["verses"]) == 57
    assert client.get("/api/corpus/115").status_code == 404
    passages = client.get("/api/passages", params={"text": "hafs-uthmani", "refs": "1:1,2:1"})
    assert [len(p["words"]) for p in passages.json()] == [4, 1]
    assert client.get("/api/passages", params={"text": "x", "refs": "a"}).status_code == 422


def run_shipped(files) -> list[dict]:
    slugs = []
    for f in files:
        shutil.copy(f, db.LEADS_DIR)
        slugs.append(f.stem)
    assert load(*slugs) == {}
    # Fewer draws: this checks that the leads run, not what they find.
    fewer = {
        "checksum": {"draws": 200},
        "checksum_bits": {"draws": 200},
        "checksum_check": {"trials": 10, "draws": 100},
        "explore": {"draws": 200},
        "explore_check": {"trials": 3, "draws": 19},
        "acronyms": {"draws": 200},
        "horizons_check": {"trials": 1, "draws": 199},
        "horizons_robustness": {"draws": 200},
        "letter_choice": {"draws": 200},
        "mushaf_order": {"draws": 200},
        "opening_order": {"draws": 200},
        "opening_rhyme": {"draws": 200},
        "shared_phrases": {"draws": 200},
        "letter_position": {"draws": 200},
        "own_letters": {"draws": 200},
        "own_letters_check": {"trials": 2, "draws": 99},
        "profile_similarity": {"draws": 200},
        "nature_check": {"trials": 2, "draws": 100},
        "nature_constants": {"draws": 200},
        "nature_letters": {"draws": 200},
        "nature_surahs": {"draws": 200},
    }
    ids = [launch(slug, parameters=fewer.get(slug, {})) for slug in slugs]
    drain()
    runs = [read(i) for i in ids]
    assert [r["error"] for r in runs] == [None] * len(ids)
    with db.open_session() as s:
        assert s.scalars(select(Run).where(Run.state == "pending")).all() == []
    return runs


SHIPPED = sorted((db.ROOT / "leads").glob("[a-z]*.py"))
PARTS = 4  # independent: `-k "part0 or part1"` runs some of them apart


@pytest.mark.parametrize("part", range(PARTS), ids=lambda i: f"part{i}")
def test_repository_leads(part):
    """Every shipped lead completes."""
    run_shipped(SHIPPED[part::PARTS])


def test_examples_cover_all_formats():
    files = [f for f in SHIPPED if "Piste d'exemple" in f.read_text("utf-8")]
    runs = run_shipped([*files, db.ROOT / "leads" / "explore.py"])
    formats = {result["format"] for r in runs for result in r["results"]}
    assert formats == {
        "series", "distribution", "matrix", "points", "network", "table", "passages",
        "links",
    }  # fmt: skip
