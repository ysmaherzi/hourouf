"""Tests that look beyond letter counts: order of the book, phrases, rhyme, initials, shapes.

Every hypothesis has a direction (surahs with the same letters are *closer*, *more* alike...),
so every p-value is one-sided. When a statistic is measured in two ways, the lower score is
kept, in the draws as in the observation.
"""

from dataclasses import dataclass

import numpy as np

from backend.explore import blocks

BATCH = 200
FAMILIES = ["الم", "الر", "حم", "autre ouverture"]


@dataclass
class Tested:
    score: float
    p_value: float
    draws: np.ndarray


def check_draws(draws: int) -> None:
    if not 19 <= draws <= 100_000:
        raise ValueError("le nombre de tirages doit être compris entre 19 et 100 000")


def greater(score: float, draws: np.ndarray) -> Tested:
    return Tested(float(score), (1 + (draws >= score - 1e-9).sum()) / (len(draws) + 1), draws)


def exchange(statistic, members: np.ndarray, surahs: list[int], rng, draws: int) -> Tested:
    """Moves the openings (rows of `members`) from surah to surah.

    Consecutive surahs with openings move as one block, because neighbours look alike.
    `statistic` takes draws × surahs × letters, and gives one score per draw.
    """
    check_draws(draws)
    having = {s for s, m in zip(surahs, members, strict=True) if m.any()}
    parts = blocks(surahs, having)
    found = []
    for start in range(0, draws, BATCH):
        moved = [
            np.concatenate([parts[i] for i in rng.permutation(len(parts))])
            for _ in range(min(BATCH, draws - start))
        ]
        found.append(statistic(members[np.array(moved)]))
    return greater(statistic(members[None])[0], np.concatenate(found))


def family(opening: str) -> str:
    return opening if opening in FAMILIES else "autre ouverture"
