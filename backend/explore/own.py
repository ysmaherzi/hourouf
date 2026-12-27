"""Does each surah stand out on its *own* opening letters? One pooled test, not one per letter.

Every test uses the same chance as the exploration: the openings move from surah to surah,
consecutive surahs with openings staying together. When several conventions are given, the
least favourable score is kept, and zero if the sign changes.
"""

from dataclasses import dataclass

import numpy as np

from backend.corpus.access import Corpus
from backend.corpus.letters import ALPHABET
from backend.explore import Search, find_group, read_values
from backend.explore.features import load_feature

BATCH = 200


def least_favourable(scores: np.ndarray) -> np.ndarray:
    """Conventions are on the last axis."""
    low, high = scores.min(axis=-1), scores.max(axis=-1)
    return np.where(low > 0, low, np.where(high < 0, high, 0.0))


@dataclass
class Tested:
    score: float
    p_value: float  # two-sided
    draws: np.ndarray


class Letters:
    """Surahs × letters: the openings, and how much each letter stands out in each surah."""

    def __init__(self, corpus: Corpus, every_convention: bool):
        values = read_values(corpus, [load_feature("letter_rate")], every_convention)
        self.search = Search(corpus, [find_group(corpus, "any")], values)
        self.surahs = self.search.surahs
        # Share of the letter at comparable length, period and order, in standard deviations.
        self.z = self.search.prepare(self.search.data).reshape(len(self.surahs), len(ALPHABET), -1)
        self.member = np.array(
            [[x in corpus.openings.get(s, "") for x in ALPHABET] for s in self.surahs], dtype=float
        )

    def test(self, statistic, rng: np.random.Generator, draws: int) -> Tested:
        """`statistic` takes draws × surahs × letters openings, and gives one score per draw."""
        if not 19 <= draws <= 100_000:
            raise ValueError("le nombre de tirages doit être compris entre 19 et 100 000")
        score = float(statistic(self.member[None])[0])
        found = np.concatenate(
            [
                statistic(self.member[self.search.shuffle(rng, min(BATCH, draws - start))])
                for start in range(0, draws, BATCH)
            ]
        )
        p = (1 + (np.abs(found) >= abs(score) - 1e-9).sum()) / (draws + 1)
        return Tested(score, p, found)


def pooled(values: np.ndarray):
    """Sum of the values (surahs × letters × conventions) on the surahs' own letters."""

    def statistic(members: np.ndarray) -> np.ndarray:
        size = np.sqrt(members.sum(axis=(1, 2)))[:, None]
        return least_favourable(np.tensordot(members, values, axes=2) / size)

    return statistic


def similarity(z: np.ndarray) -> np.ndarray:
    """Conventions × surahs × surahs: correlation of the letter profiles."""
    return np.array([np.corrcoef(z[:, :, c]) for c in range(z.shape[2])])


def shared(members: np.ndarray) -> np.ndarray:
    """Draws × surahs × surahs: opening letters in common / letters of either; 0 without any."""
    common = members @ members.transpose(0, 2, 1)
    size = members.sum(axis=2)
    either = size[:, :, None] + size[:, None, :] - common
    result = common / np.maximum(either, 1)
    result[:, np.arange(result.shape[1]), np.arange(result.shape[1])] = 0
    return result


def alike(z: np.ndarray):
    """Similarity of the surahs that share opening letters, minus that of all pairs."""
    profiles = similarity(z)
    n = profiles.shape[1]
    average = (profiles.sum(axis=(1, 2)) - n) / (n * (n - 1))
    centred = (profiles - average[:, None, None]).reshape(len(profiles), -1).T

    def statistic(members: np.ndarray) -> np.ndarray:
        weights = shared(members).reshape(len(members), -1)
        return least_favourable(weights @ centred / weights.sum(axis=1, keepdims=True))

    return statistic
