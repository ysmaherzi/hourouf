from itertools import combinations

import numpy as np
import pytest

from backend import db
from backend.corpus.access import Corpus
from backend.corpus.letters import ALPHABET
from backend.horizons import exchange
from backend.horizons.initials import occurrences
from backend.horizons.order import common_letters, explanations, neighbours, order_test, simulate
from backend.horizons.phrases import closeness
from backend.horizons.ranks import agreement, corrected, precedences, rank_test
from backend.horizons.rhyme import ending, match, verse_endings
from backend.horizons.shapes import SHAPES, distinct_shapes, undotted_choices


@pytest.fixture(scope="module")
def corpus():
    with db.open_session() as session:
        yield Corpus(session, seed=1)


@pytest.mark.parametrize(
    ("word", "expected"),
    [
        ("ٱلْعَـٰلَمِينَ", ("ī/ū", "ن")),
        ("يُؤْمِنُونَ", ("ī/ū", "ن")),
        ("ٱلرَّحِيمِ", ("ī/ū", "م")),
        ("ٱلْكِتَـٰبِ", ("ā", "ب")),
        ("خَفِيًّا", ("ā", "")),
        ("لِتَشْقَىٰٓ", ("ā", "")),
        ("ٱلْعُلَى", ("ā", "")),
        ("زَكَرِيَّآ", ("ā", "")),
        ("أَحَدٌ", ("brève", "د")),
        ("ٱلْقَارِعَةُ", ("brève", "ه")),
        ("قُرَيْشٍ", ("ay/aw", "ش")),
        ("ذِكْرِى", ("ī/ū", "")),
    ],
)
def test_ending(word, expected):
    assert ending(word) == expected


def test_match():
    assert match(("ī/ū", "م"), ("ī/ū", "ن")) == 1
    assert match(("ā", "د"), ("ā", "")) == 0.5
    assert match(("ā", "د"), ("ī/ū", "م")) == 0


def test_verses_made_of_letters_are_left_out(corpus):
    ends = verse_endings(corpus)
    assert len(ends) == 29
    assert len(ends[2]) == 285  # 286 verses, الم alone in the first
    assert len(ends[10]) == 109  # letters followed by words
    assert len(ends[42]) == 51  # two verses of letters


def test_shapes():
    for shapes in SHAPES.values():
        assert sorted("".join(shapes)) == sorted(ALPHABET)
        assert distinct_shapes(shapes, 14).sum() == pytest.approx(1)
    # Checked by listing every choice.
    small = ["ab", "cde", "f"]
    found = [sum(any(x in s for x in c) for s in small) for c in combinations("abcdef", 3)]
    assert distinct_shapes(small, 3) == pytest.approx(np.bincount(found, minlength=4) / len(found))
    assert undotted_choices(["جحخ", "رز"])[2] == pytest.approx(1 / 6)


def test_precedences():
    assert precedences(["الم", "الر"]) == sorted(
        [("ا", "ل"), ("ا", "م"), ("ل", "م"), ("ا", "ر"), ("ل", "ر")]
    )
    pairs = np.array([[0, 1], [1, 2]])
    assert agreement(np.array([[0, 1, 2], [2, 1, 0], [0, 2, 1]]), pairs).tolist() == [1, -1, 0]


def test_occurrences():
    assert occurrences("المالمال", "الم") == [0, 3]


def test_closeness():
    phrases = {1: ["a", "b"], 2: ["a", "b"], 3: ["c"], 4: ["b", "d"]}
    close = closeness(phrases, [1, 2, 3, 4])
    assert close[0, 1] == pytest.approx(1)
    assert close[0, 2] == 0 < close[0, 3] < 1


def test_order(corpus):
    common, known = common_letters(corpus), explanations(corpus)
    places = np.array(corpus.surahs, dtype=float)
    drawn = simulate(places, known["longueur"], np.random.default_rng(1), 5)
    assert all(sorted(o) == list(range(114)) for o in drawn)
    # الم, الم then المص: 1 between 2 and 3
    assert neighbours(common, np.array([1, 2])) == 1
    # Surahs with letters put side by side, whatever their length.
    together = (
        np.argsort(np.argsort([corpus.openings.get(s, "ي" * 9) for s in corpus.surahs])) + 1.0
    )
    found = order_test(together, known["longueur"], common, np.random.default_rng(1), 300)
    assert found.p_value < 0.01


def test_exchange_finds_only_a_hidden_effect():
    rng = np.random.default_rng(3)
    surahs = list(range(1, 61))
    members = np.zeros((60, 5))
    members[np.arange(0, 60, 2), rng.integers(0, 5, 30)] = 1

    def p(effect):
        values = rng.normal(size=members.shape) + effect * members
        return exchange(
            lambda m: np.tensordot(m, values, axes=2), members, surahs, rng, 199
        ).p_value

    assert np.mean([p(0) <= 0.05 for _ in range(200)]) < 0.11
    assert p(2) < 0.01


def test_ranks():
    rng = np.random.default_rng(1)
    known = {"a": ALPHABET, "b": ALPHABET[::-1]}
    scores, simulated = rank_test(known, ["ابت", "تثجح", "حخدذ"], rng, 500)
    assert scores.tolist() == [1, -1]
    assert corrected(scores, simulated).max() < 0.01


def test_moving_runs_keeps_every_surah(corpus):
    places = np.array(corpus.surahs, dtype=float)
    known = explanations(corpus)["longueur"]
    drawn = simulate(places, known, np.random.default_rng(1), 5, run=6)
    assert all(sorted(o) == list(range(114)) for o in drawn)
