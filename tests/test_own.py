import runpy

import numpy as np
import pytest

from backend import db
from backend.corpus.access import Corpus
from backend.corpus.letters import ALPHABET
from backend.explore.own import Letters, alike, least_favourable, pooled, shared, similarity


@pytest.fixture(scope="module")
def letters():
    with db.open_session() as session:
        yield Letters(Corpus(session, seed=1), False)


def test_openings(letters):
    assert letters.member.sum() == 78
    assert letters.z.shape == (len(letters.surahs), 28, 1)
    assert letters.z.std(axis=0) == pytest.approx(1, abs=0.1)


def test_shared_letters(letters):
    common = shared(letters.member[None])[0]
    at = {s: i for i, s in enumerate(letters.surahs)}
    assert common[at[2], at[3]] == 1  # الم, الم
    assert common[at[2], at[7]] == 3 / 4  # الم, المص
    assert common[at[2], at[50]] == 0
    assert common.diagonal().max() == 0


def test_least_favourable_convention():
    assert least_favourable(np.array([[1, 3], [-2, -1], [-1, 5]])).tolist() == [1, -1, 0]


@pytest.mark.parametrize("build", [pooled, alike])
def test_only_a_hidden_effect_is_found(letters, build):
    rng = np.random.default_rng(2)
    alarms = [
        letters.test(build(rng.normal(size=letters.z.shape)), rng, 99).p_value <= 0.05
        for _ in range(200)
    ]
    assert np.mean(alarms) < 0.11  # 5 % expected
    noise = rng.normal(size=letters.z.shape)
    hidden = noise + 1.5 * letters.member[:, :, None]
    assert letters.test(build(hidden), rng, 300).p_value < 0.01


def test_similarity_is_a_correlation(letters):
    profiles = similarity(letters.z)[0]
    assert profiles.diagonal() == pytest.approx(1)
    assert profiles[0, 1] == pytest.approx(
        np.corrcoef(letters.z[0, :, 0], letters.z[1, :, 0])[0, 1]
    )


def test_halves_are_counted():
    imbalance = runpy.run_path(str(db.ROOT / "leads" / "letter_choice.py"))["imbalance"]
    chosen = np.array([x in "احرسصطعقكلمنهي" for x in ALPHABET])
    assert imbalance(chosen) == 1  # 5/10, 4/8, 2/4, 3/7, 2/5
    assert imbalance(np.zeros((2, 28), dtype=bool)).tolist() == [17, 17]
