"""Do surahs that share letters share more phrases (three words in a row)?"""

from collections import Counter

import numpy as np
from scipy.stats import norm, rankdata

from backend.corpus.letters import ALPHABET
from backend.explore.own import shared
from backend.horizons import exchange

SIZE = 3
SKIPPED = 5  # verses left out in the second measure: opening formulas are often alike


def sequences(corpus, skipped: int = 0) -> dict[int, list[tuple[str, ...]]]:
    """Surah → its phrases. Opening letters are left out."""
    words = corpus.words
    words = words[~words.opening & (words.verse > skipped)]
    forms = words.form.map(corpus.letters)
    return {
        s: list(zip(*(f.tolist()[i:] for i in range(SIZE)), strict=False))
        for s, f in forms.groupby(words.surah)
    }


def closeness(phrases: dict[int, list], surahs: list[int]) -> np.ndarray:
    """Cosine of the sets of phrases, rare phrases weighing more."""
    sets = [set(phrases[s]) for s in surahs]
    spread = Counter(p for one in sets for p in one)
    weight = {p: np.log(len(surahs) / n) ** 2 for p, n in spread.items()}
    size = np.sqrt([sum(weight[p] for p in one) for one in sets])
    result = np.zeros((len(surahs),) * 2)
    for i, a in enumerate(sets):
        for j in range(i):
            result[i, j] = result[j, i] = sum(weight[p] for p in a & sets[j]) / size[i] / size[j]
    return result


def comparable(close: np.ndarray, corpus, surahs: list[int]) -> np.ndarray:
    """Removes what length, period, revelation order and distance in the book explain."""
    i, j = np.triu_indices(len(surahs), 1)
    info = corpus.info.loc[surahs]
    length = np.log(corpus.totals()[surahs].to_numpy())
    order = info.revelation_order.to_numpy(dtype=float)
    medinan = (info.period == "medinan").to_numpy(dtype=float)
    place = np.array(surahs, dtype=float)
    controls = np.column_stack(
        [
            np.ones(len(i)),
            length[i] + length[j],
            np.abs(length[i] - length[j]),
            medinan[i] + medinan[j],
            medinan[i] * medinan[j],
            np.abs(order[i] - order[j]),
            np.log(np.abs(place[i] - place[j])),
        ]
    )
    y = close[i, j]
    y = norm.ppf((rankdata(y) - 0.5) / len(y))
    y = y - controls @ np.linalg.lstsq(controls, y, rcond=None)[0]
    result = np.zeros_like(close)
    result[i, j] = result[j, i] = y / y.std()
    return result


class Phrases:
    def __init__(self, corpus, min_letters: int = 1000):
        totals = corpus.totals()
        self.surahs = [s for s in corpus.surahs if totals[s] >= min_letters]
        self.members = np.array(
            [[x in corpus.openings.get(s, "") for x in ALPHABET] for s in self.surahs], dtype=float
        )
        self.phrases = sequences(corpus)
        self.raw = closeness(self.phrases, self.surahs)
        later = closeness(sequences(corpus, SKIPPED), self.surahs)
        # Two measures: the whole surah, then without its first verses.
        self.close = np.array([comparable(c, corpus, self.surahs) for c in (self.raw, later)])

    def test(self, close, members, rng, draws, nearest: int = 1):
        """Openings moved among all surahs, then only among those that have some.

        Pairs less than `nearest` places apart in the book are left out.
        """

        def on(kept):
            values = close[:, kept][:, :, kept].reshape(len(close), -1).T
            surahs = [self.surahs[i] for i in kept]
            far = (np.abs(np.subtract.outer(surahs, surahs)) >= nearest).ravel()

            def statistic(m):
                weights = shared(m).reshape(len(m), -1) * far
                total = np.maximum(weights.sum(axis=1, keepdims=True), 1e-9)
                return (weights @ values / total).min(axis=1)

            return exchange(statistic, members[kept], surahs, rng, draws)

        return on(np.arange(len(self.surahs))), on(np.flatnonzero(members.any(axis=1)))
