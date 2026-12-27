"""The text as numbers: what a checksum could add up, under every convention.

Counts are kept per written sign, so that a neighbouring text (same composition, a few
signs more or less) can be drawn once and then read under every convention.
"""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import numpy as np

from backend.corpus.access import Corpus
from backend.corpus.letters import LETTERS
from backend.nature.letters import VALUES

ABJAD_VALUES = np.array([VALUES.get(x, 1) for x in LETTERS])  # ء counts 1, like ا


@dataclass
class Text:
    """Per surah, opening letters excluded."""

    signs: np.ndarray  # surah × sign
    basmala: np.ndarray  # surah × sign
    words: np.ndarray
    verses: np.ndarray

    def neighbours(self, rng: np.random.Generator, draws: int) -> "Text":
        """Texts of the same composition: a first axis is added, one row per draw."""
        return Text(
            *(
                rng.poisson(x, (draws, *x.shape)).astype(np.int64)
                for x in (self.signs, self.basmala, self.words, self.verses)
            )
        )

    def draw(self, i: int) -> "Text":
        return Text(self.signs[i], self.basmala[i], self.words[i], self.verses[i])


@dataclass
class Reading:
    """What a convention makes of a text."""

    code: str
    text: str
    basmala: bool
    letters: np.ndarray  # sign × letter
    weighted: np.ndarray  # per surah: sum of rank in the surah × أبجد value

    def counts(self, text: Text) -> np.ndarray:
        signs = text.signs + text.basmala if self.basmala else text.signs
        # Floats go through BLAS, and are exact at this size.
        return np.rint(signs.astype(float) @ self.letters).astype(np.int64)


def _signs(strings, signs: list[str]) -> np.ndarray:
    found = [Counter(s) for s in strings]
    return np.array([[c[x] for x in signs] for c in found], dtype=np.int64)


def read(corpus: Corpus, conventions: list[str]) -> tuple[dict[str, Text], list[Reading]]:
    texts, strings, readings = {}, {}, []
    for code in conventions:
        c = corpus.under(code)
        if c.text not in texts:
            words = c.words[~c.words.opening.astype(bool)]
            body = words.groupby("surah").form.agg("".join).reindex(c.surahs)
            basmala = c.verses.groupby("surah").basmala.first().fillna("").reindex(c.surahs)
            signs = sorted(set("".join(body) + "".join(basmala)))
            strings[c.text] = (body, basmala, signs)
            texts[c.text] = Text(
                _signs(body, signs),
                _signs(basmala, signs),
                words.groupby("surah").size().reindex(c.surahs).to_numpy(),
                c.verses.groupby("surah").size().reindex(c.surahs).to_numpy(),
            )
        body, basmala, signs = strings[c.text]
        weighted = []
        for s in c.surahs:
            letters = c.letters((basmala[s] if c.rules.basmala else "") + body[s])
            values = np.array([VALUES.get(x, 1) for x in letters], dtype=np.int64)
            weighted.append(values @ np.arange(1, len(values) + 1))
        table = np.array([[c.letters(x).count(y) for y in LETTERS] for x in signs], dtype=float)
        readings.append(Reading(c.convention, c.text, c.rules.basmala, table, np.array(weighted)))
    return texts, readings


def in_threads(function, items) -> list:
    with ThreadPoolExecutor() as pool:
        return list(pool.map(function, items))


def corrected(scores: np.ndarray, bests: list[np.ndarray]) -> np.ndarray:
    """p of each score after the whole search, under the least favourable chance."""
    return np.max(
        [
            (1 + len(b) - np.searchsorted(np.sort(b), np.asarray(scores) - 1e-9)) / (len(b) + 1)
            for b in bests
        ],
        axis=0,
    )
