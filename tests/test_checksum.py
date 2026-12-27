import numpy as np
import pytest

from backend.checksum.bits import Bits
from backend.checksum.search import COLUMNS, Search, hide, needed
from backend.checksum.text import corrected, read
from backend.corpus.access import Corpus
from backend.nature.letters import abjad


@pytest.fixture
def corpus(session):
    return Corpus(session, seed=1)


def test_reading_matches_the_counts(corpus):
    codes = [c for c in corpus.conventions if "separate" in c or "basmala" in c][::5]
    texts, readings = read(corpus, codes)
    for reading in readings:
        counts = corpus.under(reading.code).counts().to_numpy()
        assert (reading.counts(texts[reading.text]) == counts).all()


def test_sums(corpus):
    texts, readings = read(corpus, [corpus.convention])
    search = Search(texts, readings, corpus.openings, 20)
    text, reading = texts[corpus.text], readings[0]
    real = (reading.counts(text), reading.weighted, text.words, text.verses)
    totals, with_openings = corpus.totals(), corpus.totals(openings=True)
    at = {c: k for k, c in enumerate(COLUMNS)}
    for scope in search.scopes:
        pairs, alone = scope.sums(*real, pairs=True), scope.sums(*real, pairs=False)
        for k in scope.columns():  # both ways of computing agree
            assert (np.diagonal(pairs[k]) == alone[k]).all(), (scope.name, COLUMNS[k])
    surah, section, rest, group, letter = (s.sums(*real, pairs=False) for s in search.scopes)
    # Surah 50: 57 ق, opening included.
    qaf = sorted(corpus.openings).index(50)
    assert surah[at["own", True]][qaf] == 57
    assert surah[at["own", False]][qaf] == 56
    assert surah[at["total", True]][0] == with_openings[2]
    assert section[at["total", False]][2] == totals.loc[7:9].sum()
    assert rest[at["total", True]][0] == with_openings.sum() - with_openings[2]
    assert group[at["total", True]][0] == with_openings[[2, 3, 29, 30, 31, 32]].sum()
    assert letter[at["own", True]].sum() == sum(
        corpus.counts(openings=True).loc[corpus.surahs_with(x), x].sum()
        for x in corpus.opening_letters
    )


def test_order_matters_only_in_the_weighted_sum(corpus):
    _, readings = read(corpus, [corpus.convention])
    letters = corpus.letters("".join(corpus.words[corpus.words.surah == 112].form))
    expected = sum(k * (abjad(x) if x != "ء" else 1) for k, x in enumerate(letters, 1))
    assert readings[0].weighted[111] == expected


def test_only_a_hidden_checksum_is_found(corpus):
    texts, readings = read(corpus, [corpus.convention])
    rng = np.random.default_rng(3)
    fake = texts[corpus.text].neighbours(rng, 1).draw(0)
    found = Search({corpus.text: fake}, readings, corpus.openings, 40).run(rng, 200)
    assert corrected(found.scores.max(), found.bests) > 0.05
    fake = hide(fake, readings[0], corpus.openings, 19, corpus.openings)
    search = Search({corpus.text: fake}, readings, corpus.openings, 40)
    found = search.run(rng, 200)
    _, t, m = np.unravel_index(found.scores.argmax(), found.scores.shape)
    assert (search.tests[t].value, search.moduli[m], found.hits[0, t, m]) == ("abjad", 19, 29)
    assert corrected(found.scores.max(), found.bests) <= 0.05


def test_a_hidden_parity_bit_is_found(corpus):
    texts, readings = read(corpus, [corpus.convention])
    rng = np.random.default_rng(3)
    fake = texts[corpus.text].neighbours(rng, 1).draw(0)
    bits = Bits({corpus.text: fake}, readings, corpus.openings, 10)
    assert corrected(bits.run(rng, 200).scores.max(), bits.run(rng, 200).bests) > 0.05
    fake.verses[:] = 2 * fake.verses + bits.surahs
    found = bits.run(rng, 200)
    _, k, r = np.unravel_index(found.scores.argmax(), found.scores.shape)
    assert (found.kinds[k], found.remainders[r]) == (("sourates", "versets"), (2, 1))
    assert corrected(found.scores.max(), found.bests) <= 0.05


def test_needed():
    assert needed(5.0, 29, np.array([2, 19])).tolist() == [26, 10]
