"""Do words in a row spell the opening with their initials, as an abbreviation would?"""

import numpy as np

from backend.explore import Column, Search, Values, find_group
from backend.horizons import exchange

ARTICLE = "ٱل"


def initials(corpus) -> tuple:
    """Words without the opening letters, their initials, and those without the article."""
    words = corpus.words[~corpus.words.opening]
    forms = words.form.map(corpus.letters)
    words, forms = words[forms != ""], forms[forms != ""]
    article = words.form.str.startswith(ARTICLE) & (forms.str.len() > 2)
    return words, forms.str[0], forms.where(~article, forms.str[2:]).str[0]


def occurrences(text: str, opening: str) -> list[int]:
    return [i for i in range(len(text)) if text.startswith(opening, i)]


class Initials:
    def __init__(self, corpus):
        self.openings = list(dict.fromkeys(o for o in corpus.openings.values() if len(o) > 1))
        words, *ways = initials(corpus)
        texts = [way.groupby(words.surah).agg("".join) for way in ways]
        # Occurrences per 1 000 words, by surah and way of reading initials.
        self.rates = {
            o: np.array(
                [
                    [1000 * len(occurrences(t[s], o)) / len(t[s]) for t in texts]
                    for s in corpus.surahs
                ]
            )
            for o in self.openings
        }
        values = Values(
            [Column(o, o, "text", True) for o in self.openings], list(self.rates.values())
        )
        search = Search(corpus, [find_group(corpus, "any")], values)
        self.surahs = search.surahs
        # Rates at comparable length, period and order, in standard deviations.
        self.z = search.prepare(search.data).reshape(len(self.surahs), len(self.openings), -1)
        self.members = np.array(
            [[corpus.openings.get(s) == o for o in self.openings] for s in self.surahs],
            dtype=float,
        )

    def test(self, z, members, rng, draws):
        size = np.sqrt(members.sum())

        def statistic(m):
            return (np.tensordot(m, z, axes=2) / size).min(axis=1)

        return exchange(statistic, members, self.surahs, rng, draws)
