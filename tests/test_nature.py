import numpy as np
import pytest

from backend.corpus.access import Corpus
from backend.nature import sequences
from backend.nature.letters import ABJAD, VALUES, abjad, letter_scan, surah_scan
from backend.nature.numbers import Comparison, Numbers, nearest, smallest_p


@pytest.fixture
def corpus(session):
    return Corpus(session, seed=1)


def test_sources_are_read():
    elements = sequences.elements()
    assert elements.index[elements["gaz noble"]].tolist()[:4] == [2, 10, 18, 36]
    known = sequences.nuclides()
    assert known.loc[known.binding.idxmax(), ["n", "z"]].tolist() == [34, 28]  # nickel 62
    stars = sequences.stars()
    sirius = stars[stars.proper == "Sirius"].iloc[0]
    assert sirius.latitude == pytest.approx(-39.6, abs=0.1)
    assert sirius.galactic == pytest.approx(-8.9, abs=0.1)
    constants = sequences.constants().set_index("name")
    assert constants.value["speed of light in vacuum"] == 299792458
    assert constants.loc["inverse fine-structure constant", "unit"] == ""
    assert not constants.index.str.startswith("conventional").any()
    assert np.isfinite(sequences.table(range(2, 77))).all(axis=None)


def test_abjad():
    assert len(set(ABJAD)) == 28
    assert (VALUES["ي"], VALUES["ق"], VALUES["غ"]) == (10, 100, 1000)
    assert abjad("الم") == 71


@pytest.mark.parametrize("build", [surah_scan, letter_scan])
def test_scan_finds_only_a_hidden_link(corpus, build):
    scan, names, columns = build(corpus)
    rng = np.random.default_rng(4)
    assert scan.score(scan.targets, scan.ready(scan.data)).shape == (len(names), len(columns))
    scan.data = scan.random_lists(rng)
    assert scan.run(rng, 200).p_corrected.min() > 0.05
    scan.data[1][:, 3] = scan.targets[0] + 0.01 * rng.normal(size=len(scan.data[1]))
    found = scan.run(rng, 200).p_corrected
    assert found[0, scan.data[0].shape[1] + 3] <= 0.05


def test_nearest_is_circular():
    gap, position = nearest(np.array([0.05, 5.0]), np.array([9.99, 5.2]), period=10)
    assert gap == pytest.approx([0.06, 0.2])
    assert position.tolist() == [0, 1]


def test_numbers(corpus):
    numbers = Numbers(corpus)
    drawn = numbers.draw()
    assert drawn["أبجد الم"] == 71
    assert drawn["أبجد des 14 lettres"] == 693
    assert drawn["lettres de ق dans la sourate 50"] == corpus.counts().loc[50, "ق"]
    other = numbers.draw(numbers.random_letters(np.random.default_rng(1)))
    assert other["أبجد des 14 lettres"] != 693


def test_hidden_constants_are_found():
    comparison = Comparison(sequences.constants())
    rng = np.random.default_rng(2)
    logs = np.log(rng.uniform(1, 1e4, 40))
    simulated = np.array(
        [comparison.statistics(comparison.gaps(logs, turn=t)) for t in rng.uniform(0, 2.3, 300)]
    )
    logs[:5] = comparison.all[[3, 50, 120, 200, 300]]
    observed = comparison.statistics(comparison.gaps(logs))
    assert smallest_p(observed, simulated)[1] < 0.05
