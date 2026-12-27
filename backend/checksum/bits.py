"""Is the presence of an opening itself a check bit?

Each surah carries one bit (opened or not), and so does each letter (used or not). A test
asks whether these bits mark the surahs, or letters, whose sum leaves remainder r modulo m
(m = 2: a parity bit). Same two kinds of chance as in search.py.
"""

from dataclasses import dataclass

import numpy as np
from scipy.stats import hypergeom

from backend.checksum.text import ABJAD_VALUES, Reading, Text, in_threads
from backend.corpus.letters import ALPHABET, LETTERS
from backend.explore import blocks

SURAH_SUMS = ["toutes les lettres", "somme أبجد", "somme أبجد × rang", "mots", "versets"]
LETTER_SUMS = ["tout le Coran", "sourates à lettres", "sourates sans lettres"]
PLACES = [LETTERS.index(x) for x in ALPHABET]


def _table(items: int, marked: int) -> np.ndarray:
    """Score by number of items that leave the remainder, then number of marked ones."""
    sizes, hits = np.arange(items + 1)[:, None], np.arange(marked + 1)
    p = hypergeom.sf(hits - 1, items, sizes, marked)
    return -np.log10(np.clip(p, 1e-300, 1))


@dataclass
class FoundBits:
    kinds: list[tuple[str, str]]  # one per row of the scores: bits, sum
    marked: list[int]
    remainders: list[tuple[int, int]]  # one per column: modulus, remainder
    sizes: np.ndarray  # convention × kind × remainder
    hits: np.ndarray
    scores: np.ndarray
    bests: list[np.ndarray]


class Bits:
    def __init__(self, texts, readings, openings: dict[int, str], max_modulus: int):
        self.texts: dict[str, Text] = texts
        self.readings: list[Reading] = readings
        self.moduli = range(2, max_modulus + 1)
        n = next(iter(texts.values())).signs.shape[0]
        surahs = list(range(1, n + 1))
        self.runs = blocks(surahs, openings)
        self.surahs = np.isin(surahs, list(openings))
        self.letters = np.isin(list(ALPHABET), list("".join(openings.values())))
        self.tables = [_table(len(b), int(b.sum())) for b in (self.surahs, self.letters)]
        self.remainders = [(m, r) for m in self.moduli for r in range(m)]

    @property
    def size(self) -> int:
        kinds = len(SURAH_SUMS) + len(LETTER_SUMS)
        return len(self.readings) * kinds * len(self.remainders)

    def _sums(self, counts, weighted, words, verses) -> list[tuple[int, np.ndarray]]:
        used = counts[..., PLACES]
        opened = used[..., self.surahs, :].sum(axis=-2)
        every = used.sum(axis=-2)
        by_surah = [counts.sum(-1), counts @ ABJAD_VALUES, weighted, words, verses]
        return [(0, x) for x in by_surah] + [(1, x) for x in (every, opened, every - opened)]

    def run(self, rng: np.random.Generator, draws: int) -> FoundBits:
        if not 100 <= draws <= 100_000:
            raise ValueError("le nombre de tirages doit être compris entre 100 et 100 000")
        # Surahs with letters that follow one another move together, as in the exploration.
        order = [
            np.concatenate([self.runs[i] for i in rng.permutation(len(self.runs))])
            for _ in range(draws)
        ]
        moved = [
            self.surahs[np.array(order)].T.astype(np.float32),
            np.array([rng.permutation(self.letters) for _ in range(draws)]).T.astype(np.float32),
        ]
        drawn = {name: text.neighbours(rng, draws) for name, text in self.texts.items()}
        jobs = list(zip(self.readings, rng.spawn(len(self.readings)), strict=True))
        parts = in_threads(lambda job: self._read(*job, moved, drawn[job[0].text]), jobs)
        sizes, hits, scores, exchanged, neighbours = zip(*parts, strict=True)
        return FoundBits(
            [("sourates", x) for x in SURAH_SUMS] + [("lettres", x) for x in LETTER_SUMS],
            [int(self.surahs.sum())] * len(SURAH_SUMS)
            + [int(self.letters.sum())] * len(LETTER_SUMS),
            self.remainders,
            np.array(sizes),
            np.array(hits),
            np.array(scores),
            [np.max(exchanged, axis=0), np.max(neighbours, axis=0)],
        )

    def _leaves(self, values: np.ndarray) -> np.ndarray:
        """Items → remainder × items, 1 where the item leaves the remainder."""
        return np.concatenate([values % m == np.arange(m)[:, None] for m in self.moduli])

    def _read(self, reading: Reading, rng, moved, drawn: Text):
        text, draws = self.texts[reading.text], len(drawn.words)
        real = self._sums(reading.counts(text), reading.weighted, text.words, text.verses)
        other = self._sums(
            reading.counts(drawn),
            rng.poisson(reading.weighted, (draws, len(text.words))).astype(np.int64),
            drawn.words,
            drawn.verses,
        )
        marks = [self.surahs, self.letters]
        exchanged, neighbours = np.zeros(draws), np.zeros(draws)
        sizes, hits, scores = [], [], []
        for (which, values), (_, others) in zip(real, other, strict=True):
            table, marked = self.tables[which], marks[which]
            leaves = self._leaves(values)
            size, hit = leaves.sum(axis=1), leaves[:, marked].sum(axis=1)
            sizes.append(size)
            hits.append(hit)
            scores.append(table[size, hit])
            overlap = np.rint(leaves.astype(np.float32) @ moved[which]).astype(int)
            np.maximum(exchanged, table[size[:, None], overlap].max(axis=0), out=exchanged)
            rows = np.arange(draws)[:, None]
            for m in self.moduli:
                at = (rows * m + others % m).astype(np.int64)
                size = np.bincount(at.ravel(), minlength=draws * m)
                hit = np.bincount(at[:, marked].ravel(), minlength=draws * m)
                best = table[size, hit].reshape(draws, m).max(axis=1)
                np.maximum(neighbours, best, out=neighbours)
        return np.array(sizes), np.array(hits), np.array(scores), exchanged, neighbours
