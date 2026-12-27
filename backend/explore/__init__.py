"""Crosses groups of surahs with properties of the text, and corrects for the whole search.

A *group* is a set of surahs defined by their opening letters. A *feature* gives one value
per surah (see features/). Every group is tested against every feature.

- Values become normal scores of their ranks, so that no extreme surah decides alone.
- The score of a test is a partial correlation × √degrees of freedom: roughly a standard
  normal when there is no link. Length, period and revelation order are controlled for,
  except for the features that describe them (`adjust=False`).
- A feature counted under several conventions keeps its least favourable score, and zero
  if the sign changes: a link must not depend on the way of counting.
- Chance is simulated by moving the openings. Consecutive surahs with openings move as one
  block, because neighbouring surahs look alike.
- The corrected p-value compares a score with the best score of each *whole* simulated search.
"""

from dataclasses import dataclass, field
from itertools import combinations

import numpy as np
import pandas as pd
from scipy.stats import norm, rankdata

from backend.corpus.access import Corpus
from backend.explore.features import LoadedFeature

BATCH = 100  # draws computed together


# --- Groups ------------------------------------------------------------------


@dataclass(frozen=True)
class Group:
    id: str  # any, letters:حم (contains all of them), exact:الم
    label: str
    surahs: tuple[int, ...]


def find_group(corpus: Corpus, id_: str) -> Group:
    kind, _, letters = id_.partition(":")
    openings = corpus.openings
    if id_ == "any":
        return Group(id_, "toutes les ouvertures", tuple(openings))
    if kind == "letters" and letters:
        surahs = tuple(s for s, o in openings.items() if set(letters) <= set(o))
        label = "contient " + " + ".join(letters)
    elif kind == "exact":
        surahs = tuple(s for s, o in openings.items() if o == letters)
        label = f"ouverture {letters}"
    else:
        raise ValueError(f"groupe inconnu : {id_}")
    if not surahs:
        raise ValueError(f"aucune sourate dans le groupe {id_}")
    return Group(id_, label, surahs)


def all_groups(corpus: Corpus, min_surahs: int = 2) -> list[Group]:
    """Single letters, pairs, triples, exact openings. The same set of surahs is kept once."""
    ids = ["any"]
    for size in (1, 2, 3):
        for letters in combinations(corpus.opening_letters, size):
            if any(set(letters) <= set(o) for o in corpus.openings.values()):
                ids.append("letters:" + "".join(letters))
    ids += [f"exact:{o}" for o in dict.fromkeys(corpus.openings.values())]
    kept: dict[tuple[int, ...], Group] = {}
    for group in (find_group(corpus, i) for i in ids):
        if len(group.surahs) < min_surahs:
            continue
        same = kept.get(group.surahs)
        if same is None:
            kept[group.surahs] = group
        elif group.id.startswith("letters:") and len(group.id) == len(same.id):
            # ا and ل open the same surahs: one test, both named.
            also = " + ".join(group.id.removeprefix("letters:"))
            kept[group.surahs] = Group(same.id, f"{same.label} = {also}", same.surahs)
    return list(kept.values())


# --- Values ------------------------------------------------------------------


@dataclass(frozen=True)
class Column:
    """One tested property."""

    id: str
    label: str
    family: str
    adjust: bool


@dataclass
class Values:
    """Values by surah. A property has one column per convention it is counted under."""

    columns: list[Column] = field(default_factory=list)
    arrays: list[np.ndarray] = field(default_factory=list)  # surahs × conventions

    def table(self, surahs: list[int], positions: list[int]) -> tuple[np.ndarray, np.ndarray]:
        data = np.concatenate([a[positions] for a in self.arrays], axis=1)
        starts = np.cumsum([0] + [a.shape[1] for a in self.arrays[:-1]])
        return data, starts


def read_values(
    corpus: Corpus, features: list[LoadedFeature], every_convention: bool = False
) -> Values:
    corpora = [corpus]
    if every_convention and any(f.declared.every_convention for f in features):
        corpora = [corpus.under(code) for code in corpus.conventions]
    values = Values()
    for f in features:
        used = corpora if f.declared.every_convention else [corpus]
        frames = [f.frame(c) for c in used]
        for name in frames[0].columns:
            values.columns.append(
                Column(
                    id=f"{f.slug}:{name}" if name else f.slug,
                    label=f"{f.declared.title} : {name}" if name else f.declared.title,
                    family=f.declared.family,
                    adjust=f.declared.adjust,
                )
            )
            values.arrays.append(np.column_stack([frame[name] for frame in frames]))
    if not values.columns:
        raise ValueError("aucune propriété à tester dans features/")
    return values


def normal_scores(data: np.ndarray) -> np.ndarray:
    ranks = rankdata(data, axis=0)
    return norm.ppf((ranks - 0.5) / len(data))


# --- Tests -------------------------------------------------------------------


def blocks(surahs: list[int], openings: dict[int, str]) -> list[np.ndarray]:
    """Positions that move together: runs of consecutive surahs with openings."""
    result: list[list[int]] = []
    previous = None
    for position, surah in enumerate(surahs):
        if surah in openings and previous == surah - 1 and previous in openings:
            result[-1].append(position)
        else:
            result.append([position])
        previous = surah
    return [np.array(b) for b in result]


@dataclass
class Outcome:
    scores: np.ndarray  # groups × properties
    p_values: np.ndarray  # each test alone
    p_corrected: np.ndarray  # after the whole search
    best_by_chance: np.ndarray  # best absolute score of each draw


class Search:
    """The surahs compared, their groups and values, ready to be tested."""

    def __init__(
        self,
        corpus: Corpus,
        groups: list[Group],
        values: Values,
        min_letters: int = 1000,
    ):
        totals = corpus.totals()
        # Shares are unstable in very short surahs, and no surah with openings is that short.
        self.surahs = [s for s in corpus.surahs if totals[s] >= min_letters]
        if lost := set(corpus.openings) - set(self.surahs):
            raise ValueError(f"min_letters écarte des sourates à lettres : {sorted(lost)}")
        positions = [corpus.surahs.index(s) for s in self.surahs]
        self.groups, self.columns = groups, values.columns
        self.members = np.array([np.isin(self.surahs, g.surahs) for g in groups], dtype=float)
        self.blocks = blocks(self.surahs, corpus.openings)
        info = corpus.info.loc[self.surahs]
        controls = np.column_stack(
            [
                np.ones(len(self.surahs)),
                np.log(totals[self.surahs]),
                info.period == "medinan",
                info.revelation_order,
            ]
        ).astype(float)
        # One orthonormal basis per case: without controls (mean only), then with them.
        self._bases = [np.linalg.qr(controls[:, :1])[0], np.linalg.qr(controls)[0]]
        data, self._starts = values.table(self.surahs, positions)
        self._sizes = np.diff([*self._starts, data.shape[1]])
        self._adjusted = np.repeat([c.adjust for c in self.columns], self._sizes).astype(int)
        self.data = normal_scores(data)
        self._ready = self.prepare(self.data)

    def prepare(self, data: np.ndarray) -> np.ndarray:
        """Removes the controls, then scales so that a product with a group gives the score."""
        result = np.zeros_like(data)
        for case, basis in enumerate(self._bases):
            chosen = self._adjusted == case
            y = data[:, chosen]
            y = y - basis @ (basis.T @ y)
            size = np.sqrt((y**2).sum(axis=0))
            size[size < 1e-9] = np.inf  # constant property: score 0
            result[:, chosen] = y / size * np.sqrt(len(y) - basis.shape[1] - 1)
        return result

    def score(self, members: np.ndarray, ready: np.ndarray | None = None) -> np.ndarray:
        """Scores of … × groups × surahs memberships, as … × groups × properties."""
        ready = self._ready if ready is None else ready
        sizes = np.stack(
            [
                np.sqrt(np.maximum((members**2).sum(-1) - ((members @ b) ** 2).sum(-1), 1e-9))
                for b in self._bases
            ],
            axis=-1,
        )
        z = members @ ready / sizes[..., self._adjusted]
        low = np.minimum.reduceat(z, self._starts, axis=-1)
        high = np.maximum.reduceat(z, self._starts, axis=-1)
        return np.where(low > 0, low, np.where(high < 0, high, 0.0))

    def shuffle(self, rng: np.random.Generator, draws: int) -> np.ndarray:
        """Draws × surahs: the surah whose opening each position receives."""
        order = range(len(self.blocks))
        return np.array(
            [np.concatenate([self.blocks[i] for i in rng.permutation(order)]) for _ in range(draws)]
        )

    def simulate(self, rng: np.random.Generator, draws: int, ready: np.ndarray | None = None):
        """Scores of the whole search after moving the openings, batch by batch."""
        for start in range(0, draws, BATCH):
            moved = self.shuffle(rng, min(BATCH, draws - start))
            yield self.score(self.members[:, moved].transpose(1, 0, 2), ready)

    def run(self, rng: np.random.Generator, draws: int) -> Outcome:
        if not 100 <= draws <= 100_000:
            raise ValueError("le nombre de tirages doit être compris entre 100 et 100 000")
        scores = self.score(self.members)
        size = np.abs(scores) - 1e-9
        alone = np.ones(scores.shape)  # the observation counts as one draw
        best = []
        for simulated in self.simulate(rng, draws):
            simulated = np.abs(simulated)
            alone += (simulated >= size).sum(axis=0)
            best.append(simulated.max(axis=(1, 2)))
        best = np.sort(np.concatenate(best))
        reached = draws - np.searchsorted(best, size, side="left")
        return Outcome(scores, alone / (draws + 1), (1 + reached) / (draws + 1), best)


def raw_values(corpus: Corpus, feature: LoadedFeature, name: str) -> pd.Series:
    frame = feature.frame(corpus)
    if name not in frame.columns:
        raise ValueError(f"propriété inconnue : {feature.slug}:{name}")
    return frame[name]
