"""Do surahs that share letters stand side by side more than their length explains?"""

import numpy as np
from scipy.stats import rankdata

from backend.corpus.letters import ALPHABET
from backend.explore.own import shared
from backend.horizons import Tested, check_draws, greater

STRATA = 4


def common_letters(corpus) -> np.ndarray:
    """Surahs × surahs: opening letters in common / letters of either."""
    members = [[x in corpus.openings.get(s, "") for x in ALPHABET] for s in corpus.surahs]
    return shared(np.array(members, dtype=float)[None])[0]


def explanations(corpus) -> dict[str, np.ndarray]:
    """What may explain the place of a surah without the letters."""
    length = rankdata(-corpus.totals().to_numpy())
    one = np.ones(len(length))
    info = corpus.info
    return {
        "longueur": np.column_stack([one, length]),
        "longueur, période et révélation": np.column_stack(
            [one, length, info.period == "medinan", info.revelation_order]
        ).astype(float),
    }


def neighbours(common: np.ndarray, orders: np.ndarray, distance: int = 1) -> np.ndarray:
    """Letters shared by surahs `distance` places apart, summed, for each order."""
    return common[orders[..., :-distance], orders[..., distance:]].sum(axis=-1)


def simulate(places: np.ndarray, known: np.ndarray, rng, draws: int) -> np.ndarray:
    """Orders that depart from the explanation as much as the real one, but at random.

    The gaps to the explanation are exchanged between surahs of comparable expected place.
    """
    expected = known @ np.linalg.lstsq(known, places, rcond=None)[0]
    gaps = places - expected
    moved = np.tile(gaps, (draws, 1))
    for part in np.array_split(np.argsort(expected, kind="stable"), STRATA):
        moved[:, part] = rng.permuted(np.tile(gaps[part], (draws, 1)), axis=1)
    return np.argsort(expected + moved, axis=1, kind="stable")


def order_test(places: np.ndarray, known: np.ndarray, common: np.ndarray, rng, draws) -> Tested:
    check_draws(draws)
    score = neighbours(common, np.argsort(places, kind="stable"))
    return greater(score, neighbours(common, simulate(places, known, rng, draws)))
