from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from backend import db
from backend.api import app
from backend.corpus.access import Corpus
from backend.explore import (
    Column,
    Search,
    Values,
    all_groups,
    blocks,
    find_group,
    proposals,
    read_values,
)
from backend.explore.features import load_feature, load_features
from backend.explore.vocabulary import shares

client = TestClient(app)


@pytest.fixture
def corpus(session):
    return Corpus(session, seed=1)


def search_on(corpus, groups, *series, adjust=True):
    columns = [Column(str(i), str(i), "test", adjust) for i in range(len(series))]
    return Search(corpus, groups, Values(columns, [np.asarray(s, dtype=float) for s in series]))


def test_groups(corpus):
    groups = all_groups(corpus)
    by_id = {g.id: g for g in groups}
    assert len({g.surahs for g in groups}) == len(groups)
    assert by_id["letters:ا"].label == "contient ا = ل"
    assert by_id["exact:حم"].surahs == (40, 41, 43, 44, 45, 46)
    assert len(by_id["any"].surahs) == 29
    assert "letters:ك" not in by_id  # a single surah
    assert find_group(corpus, "letters:ك").surahs == (19,)
    for wrong in ("letters:ب", "letters:", "x"):
        with pytest.raises(ValueError):
            find_group(corpus, wrong)


def test_neighbours_move_together(corpus):
    found = blocks(corpus.surahs, corpus.openings)
    runs = [[corpus.surahs[p] for p in b] for b in found if len(b) > 1]
    assert runs == [[2, 3], [10, 11, 12, 13, 14, 15], [19, 20], [*range(26, 33)], [*range(40, 47)]]
    search = search_on(corpus, all_groups(corpus), np.arange(114.0)[:, None])
    for draw in search.shuffle(np.random.default_rng(1), 5):
        assert sorted(draw) == list(range(len(search.surahs)))


def test_hidden_link_is_found_and_length_is_not(corpus):
    groups = all_groups(corpus)
    rng = np.random.default_rng(3)
    noise = rng.normal(size=(114, 3))
    target = next(i for i, g in enumerate(groups) if g.id == "letters:م")
    member = np.isin(corpus.surahs, groups[target].surahs)
    linked = noise[:, [0]] + 4 * member[:, None]
    # Follows length only: surahs with openings are longer, but that is controlled for.
    length = np.log(corpus.totals().to_numpy())[:, None] + 0.1 * noise[:, [1]]
    out = search_on(corpus, groups, linked, length, noise[:, [2]]).run(rng, 500)
    assert out.p_corrected[target, 0] < 0.01
    assert out.p_corrected[:, 1:].min() > 0.05
    assert (out.p_corrected >= out.p_values - 1e-12).all()


def test_score_is_the_partial_correlation(corpus):
    y = np.random.default_rng(5).normal(size=(114, 1))
    group = find_group(corpus, "letters:ر")
    search = search_on(corpus, [group], y)
    info = corpus.info.loc[search.surahs]
    controls = np.column_stack(
        [
            np.ones(len(info)),
            np.log(corpus.totals()[search.surahs]),
            info.period == "medinan",
            info.revelation_order,
        ]
    ).astype(float)

    def residual(v):
        return v - controls @ np.linalg.lstsq(controls, v, rcond=None)[0]

    r = np.corrcoef(residual(search.data[:, 0]), residual(search.members[0]))[0, 1]
    assert search.score(search.members)[0, 0] == pytest.approx(r * np.sqrt(len(info) - 5))


def test_least_favourable_convention_is_kept(corpus):
    y = np.random.default_rng(5).normal(size=(114, 1))
    group = [find_group(corpus, "letters:ر")]
    alone = search_on(corpus, group, y).score
    members = search_on(corpus, group, y).members
    mixed = search_on(corpus, group, np.hstack([y, -y]), np.hstack([y, y]), np.zeros((114, 1)))
    assert mixed.score(members)[0].tolist() == pytest.approx([0, alone(members)[0, 0], 0])


def test_shipped_features(corpus):
    values = read_values(corpus, load_features())
    ids = [c.id for c in values.columns]
    assert len(ids) == len(set(ids))
    assert not any(i.startswith("common_roots") for i in ids)  # no morphology file in the tests
    start = load_feature("book_mentions").frame(corpus)["trois premiers versets"]
    assert start[2] == 1  # ذلك الكتاب
    assert start[112] == 0
    rhyme = load_feature("rhyme").frame(corpus)
    assert rhyme.loc[112, "د"] == 100
    assert corpus.letters("ٱلْكِتَـٰبُ") == "الكتب"


def test_shares_ignore_missing_items():
    items = pd.Series(["a", "a", None, "b"])
    table = shares(items, pd.Series([1, 1, 1, 2]), 1)
    assert table["a"].round(1).to_dict() == {1: 66.7, 2: 0}


# --- Proposals: the API is replaced, nothing is sent ---------------------------

GOOD = proposals.Proposal(
    slug="Hapax Share!",
    title="Mots « uniques »",
    rationale='Avec "guillemets"\net retour',
    family="text",
    adjust=True,
    every_convention=False,
    code="def compute(corpus):\n    return corpus.totals()",
)


def answer(monkeypatch, *found, stop_reason="end_turn"):
    sent = {}

    def parse(**request):
        sent.update(request)
        output = proposals.Proposals(proposals=list(found))
        return SimpleNamespace(stop_reason=stop_reason, parsed_output=output)

    fake = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(parse=parse)))
    monkeypatch.setattr(proposals.anthropic, "Anthropic", lambda: fake)
    return sent


def test_proposal_cycle(monkeypatch, corpus):
    broken = GOOD.model_copy(update={"slug": "broken", "code": "def"})
    escape = GOOD.model_copy(update={"slug": "../../outside"})
    sent = answer(monkeypatch, GOOD, broken, escape)
    assert client.post("/api/proposals", json={"count": 3}).json() == ["hapax_share", "outside"]
    assert "letter_rate.py" in sent["messages"][0]["content"]
    # Not used until accepted.
    assert "hapax_share" not in [f["slug"] for f in client.get("/api/features").json()]
    left = client.post("/api/proposals/outside", json={"accept": False}).json()
    assert [p["slug"] for p in left] == ["hapax_share"]
    assert (db.FEATURES_DIR / "_rejected" / "outside.py").exists()
    assert client.post("/api/proposals/hapax_share", json={"accept": True}).json() == []
    try:
        declared = load_feature("hapax_share").declared
        assert (declared.title, declared.rationale) == (GOOD.title, GOOD.rationale)
        # The name is taken: a new proposal gets another one.
        assert client.post("/api/proposals", json={}).json()[0] == "hapax_share_2"
    finally:
        (db.FEATURES_DIR / "hapax_share.py").unlink()
    assert client.post("/api/proposals/unknown", json={"accept": True}).status_code == 404


def test_proposal_failures(monkeypatch):
    answer(monkeypatch, GOOD, stop_reason="refusal")
    response = client.post("/api/proposals", json={})
    assert response.status_code == 502
    assert "refusal" in response.json()["detail"]


def test_missing_credentials(monkeypatch):
    def parse(**_):
        raise TypeError("Could not resolve authentication method.")

    fake = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(parse=parse)))
    monkeypatch.setattr(proposals.anthropic, "Anthropic", lambda: fake)
    assert "ANTHROPIC_API_KEY" in client.post("/api/proposals", json={}).json()["detail"]


def test_broken_feature_is_reported():
    file = db.FEATURES_DIR / "broken.py"
    file.write_text("def", encoding="utf-8")
    try:
        listed = {f["slug"]: f["error"] for f in client.get("/api/features").json()}
        assert "SyntaxError" in listed["broken"]
        with pytest.raises(RuntimeError, match="broken"):
            load_features()
    finally:
        file.unlink()
