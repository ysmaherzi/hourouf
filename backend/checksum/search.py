"""Does a value drawn from the opening equal a sum over the text, modulo m?

A test is: a scope (which part of the text), a sum, a value of the opening, a relation and
a modulus, under a convention. It counts the openings for which the relation holds. Its
score is -log10 of the binomial chance of holding that often.

Chance is simulated twice, and the least favourable p-value is kept:
- the openings are exchanged, the text stays;
- the openings stay, the text is replaced by a neighbour (see text.py). A checksum is
  precisely what such a change breaks.
"""

from dataclasses import dataclass

import numpy as np
from scipy.special import bdtrc

from backend.checksum.text import ABJAD_VALUES, Reading, Text, in_threads
from backend.corpus.letters import ALPHABET, LETTERS
from backend.nature.letters import ABJAD, abjad

SCOPES = {
    "surah": "sa sourate",
    "section": "jusqu'à l'ouverture suivante",
    "rest": "reste du Coran",
    "group": "sourates de même ouverture",
    "letter": "sourates ayant la lettre",
}
SUMS = {
    "own": "ses lettres",
    "total": "toutes les lettres",
    "abjad": "somme أبجد",
    "weighted": "somme أبجد × rang",
    "words": "mots",
    "verses": "versets",
}
VALUES = {
    "zero": "0 (divisible)",
    "length": "nombre de lettres",
    "abjad": "valeur أبجد",
    "alphabet": "rangs ordre هجائي",
    "abjad_rank": "rangs ordre أبجد",
}
COLUMNS = [
    *((s, False) for s in SUMS),
    *((s, True) for s in ("own", "total", "abjad", "weighted")),
]  # sum, opening letters included


class Scope:
    def __init__(self, name: str, openings: list[str], places: np.ndarray):
        """Places: opening × surah, 1 where the surah belongs to the scope of the opening."""
        self.name, self.openings, self.places = name, openings, places.astype(np.int64)
        self.n = len(openings)
        self.member = np.array([[x in o for x in LETTERS] for o in openings], dtype=np.int64)
        self.length = np.array([len(o) for o in openings])
        self.abjad = np.array([abjad(o) for o in openings])
        order = [[ABJAD.index(x) + 1 for x in o] for o in openings]
        self.weighted = np.array(
            [sum(k * abjad(x) for k, x in enumerate(o, 1)) for o in openings], dtype=np.int64
        )
        self.values = {
            "zero": np.zeros(self.n, dtype=np.int64),
            "length": self.length,
            "abjad": self.abjad,
            "alphabet": np.array([sum(ALPHABET.index(x) + 1 for x in o) for o in openings]),
            "abjad_rank": np.array([sum(o) for o in order]),
        }
        # A sum equal to the value (1), or that the value brings back to zero (-1).
        self.targets = [("zero", 1)] + [(v, r) for v in VALUES if v != "zero" for r in (1, -1)]

    def columns(self) -> list[int]:
        """With single letters, the rank of the openings has no meaning: only `own` keeps them."""
        return [
            k
            for k, (s, included) in enumerate(COLUMNS)
            if self.name != "letter" or not included or s == "own"
        ]

    def sums(self, counts, weighted, words, verses, pairs: bool) -> list[np.ndarray]:
        """One array per column. Pairs: every opening (rows) set against every place
        (columns). Otherwise each opening against its own place, on the last axis."""

        def at(x):  # an attribute of the opening
            return x[:, None] if pairs else x

        def over(x):  # a sum over the place
            return x @ self.places.T

        letters = np.swapaxes(self.places @ counts, -1, -2)  # letter × place
        if pairs:
            own = self.member @ letters
        else:
            own = np.einsum("nl,...ln->...n", self.member, letters)
        value = counts @ ABJAD_VALUES
        total, value_at, weighted_at = over(counts.sum(-1)), over(value), over(weighted)
        plain = [own, total, value_at, weighted_at, over(words), over(verses)]
        length, sum_, rank = at(self.length), at(self.abjad), at(self.weighted)
        if self.name == "rest":  # everything but the opening and its surah
            opened = self.places.argmin(axis=1)
            every = np.array([[o.count(x) for x in LETTERS] for o in self.openings]).sum(axis=0)
            shifted = self.weighted + self.length * value[..., opened]
            included = [
                own + at(self.member @ every) - length,
                total + self.length.sum() - length,
                value_at + self.abjad.sum() - sum_,
                weighted_at + shifted.sum(-1, keepdims=True) - shifted,
            ]
        else:
            copies = self.places.sum(axis=1)
            included = [
                own + copies * length,
                total + copies * length,
                value_at + copies * sum_,
                weighted_at + copies * rank + length * value_at,
            ]
        shape = (self.n, self.n) if pairs else (*counts.shape[:-2], self.n)
        return [np.broadcast_to(x, shape) for x in plain + included]


def scopes(openings: dict[int, str], surahs: list[int]) -> list[Scope]:
    opened = sorted(openings)
    texts = [openings[s] for s in opened]
    surahs = np.array(surahs)
    ends = [*opened[1:], surahs[-1] + 1]
    distinct = list(dict.fromkeys(texts))
    present = [x for x in ALPHABET if x in "".join(texts)]

    def among(chosen):
        return np.isin(surahs, chosen)

    return [
        Scope("surah", texts, np.array([surahs == s for s in opened])),
        Scope(
            "section",
            texts,
            np.array([(surahs >= a) & (surahs < b) for a, b in zip(opened, ends, strict=True)]),
        ),
        Scope("rest", texts, np.array([surahs != s for s in opened])),
        Scope(
            "group",
            distinct,
            np.array([among([s for s in opened if openings[s] == o]) for o in distinct]),
        ),
        Scope(
            "letter",
            present,
            np.array([among([s for s in opened if x in openings[s]]) for x in present]),
        ),
    ]


@dataclass
class Test:
    scope: Scope
    column: int
    value: str
    relation: int


@dataclass
class Found:
    hits: np.ndarray  # convention × test × modulus
    expected: np.ndarray  # chance of holding for one opening
    scores: np.ndarray
    exchanged: np.ndarray  # best score per draw and modulus, openings exchanged
    neighbours: np.ndarray  # the same, text replaced

    @property
    def bests(self) -> list[np.ndarray]:
        return [self.exchanged.max(axis=1), self.neighbours.max(axis=1)]


class Search:
    def __init__(
        self,
        texts: dict[str, Text],
        readings: list[Reading],
        openings: dict[int, str],
        max_modulus: int,
    ):
        self.texts, self.readings = texts, readings
        self.moduli = np.arange(2, max_modulus + 1)
        n = next(iter(texts.values())).signs.shape[0]
        self.scopes = scopes(openings, list(range(1, n + 1)))
        self.tests = [
            Test(scope, column, value, relation)
            for scope in self.scopes
            for column in scope.columns()
            for value, relation in scope.targets
            # A sum that ignores the opening, set against 0, does not involve the letters.
            if value != "zero" or COLUMNS[column][0] == "own"
        ]

    @property
    def size(self) -> int:
        return len(self.readings) * len(self.tests) * len(self.moduli)

    def run(self, rng: np.random.Generator, draws: int) -> Found:
        if not 100 <= draws <= 100_000:
            raise ValueError("le nombre de tirages doit être compris entre 100 et 100 000")
        exchanges = {}
        for scope in self.scopes:
            if scope.n not in exchanges:
                moves = np.array([rng.permutation(scope.n) for _ in range(draws)])
                # One-hot over the (opening, place) pairs, one column per draw.
                exchanges[scope.n] = np.zeros((scope.n**2, draws), dtype=np.float32)
                at = np.arange(scope.n) * scope.n + moves
                exchanges[scope.n][at, np.arange(draws)[:, None]] = 1
        drawn = {name: text.neighbours(rng, draws) for name, text in self.texts.items()}
        jobs = list(zip(self.readings, rng.spawn(len(self.readings)), strict=True))
        parts = in_threads(lambda job: self._read(*job, exchanges, drawn[job[0].text]), jobs)
        hits, expected, scores, exchanged, neighbours = zip(*parts, strict=True)
        return Found(
            np.array(hits),
            np.array(expected),
            np.array(scores),
            np.max(exchanged, axis=0),
            np.max(neighbours, axis=0),
        )

    def _read(self, reading: Reading, rng, exchanges, drawn: Text):
        text = self.texts[reading.text]
        moduli, draws = self.moduli, len(drawn.words)
        real = (reading.counts(text), reading.weighted, text.words, text.verses)
        other = (
            reading.counts(drawn),
            rng.poisson(reading.weighted, (draws, len(text.words))).astype(np.int64),
            drawn.words,
            drawn.verses,
        )
        exchanged = np.zeros((draws, len(moduli)))
        neighbours = np.zeros((draws, len(moduli)))
        hits, expected, scores = [], [], []
        for scope in self.scopes:
            n = scope.n
            pairs, alone = scope.sums(*real, pairs=True), scope.sums(*other, pairs=False)
            for column in scope.columns():
                targets = [
                    t for t in scope.targets if t[0] != "zero" or COLUMNS[column][0] == "own"
                ]
                # target × modulus × opening
                wanted = np.array(
                    [(r * scope.values[v]) % moduli[:, None] for v, r in targets], dtype=np.int16
                )
                residues = (pairs[column] % moduli[:, None, None]).astype(np.int16)
                holds = (residues == wanted[..., None]).reshape(len(targets), len(moduli), n * n)
                holds = holds.astype(np.float32)
                count = holds[..., :: n + 1].sum(axis=-1).astype(int)
                residues = (alone[column] % moduli[:, None, None]).astype(np.int16)
                near = np.array(
                    [np.count_nonzero(residues == w[:, None, :], axis=-1) for w in wanted]
                )  # target × modulus × draw
                # Read on the neighbours: the real text must not weigh on its own yardstick.
                chance = np.maximum(near.mean(axis=-1) / n, 1 / moduli)
                # Score for each possible number of hits.
                table = -np.log10(np.maximum(bdtrc(np.arange(-1, n), n, chance[..., None]), 1e-300))
                table[..., 0] = 0
                hits.append(count)
                expected.append(chance)
                scores.append(np.take_along_axis(table, count[..., None], -1)[..., 0])
                moved = np.rint(holds @ exchanges[n]).astype(int)
                for simulated, best in ((moved, exchanged), (near, neighbours)):
                    reached = np.take_along_axis(table, simulated, -1).max(axis=0)
                    np.maximum(best, reached.T, out=best)
        parts = (np.concatenate(x) for x in (hits, expected, scores))
        return *parts, exchanged, neighbours


def needed(threshold: float, n: int, moduli: np.ndarray) -> np.ndarray:
    """Openings, out of n, for which a relation must hold to reach the threshold."""
    chance = bdtrc(np.arange(-1, n), n, 1 / moduli[:, None])
    chance[:, 0] = 1
    reached = -np.log10(np.maximum(chance, 1e-300)) >= threshold
    return np.where(reached.any(axis=1), reached.argmax(axis=1), np.nan)


def hide(text: Text, reading: Reading, openings: dict[int, str], modulus: int, chosen) -> Text:
    """The same text with a true checksum in the chosen surahs: a few letters are added, until
    the number of letters equals the أبجد value of the opening."""
    signs = text.signs.copy()
    spare = int(np.flatnonzero(reading.letters[:, LETTERS.index("ل")] == 1)[0])
    totals = reading.counts(text).sum(axis=1)
    for s in chosen:
        signs[s - 1, spare] += (abjad(openings[s]) - totals[s - 1]) % modulus
    return Text(signs, text.basmala, text.words, text.verses)
