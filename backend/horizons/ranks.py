"""Do the letters inside an opening follow a known order of the alphabet?"""

from itertools import combinations

import numpy as np

from backend.corpus.letters import ALPHABET
from backend.nature.letters import ABJAD

# From the throat to the lips, order attributed to سيبويه; ا stands for the hamza.
ARTICULATION = "اهعحغخكقضجشيلرنطدتصزسظذثفبمو"
assert sorted(ARTICULATION) == sorted(ALPHABET) == sorted(ABJAD)


def orders(corpus) -> dict[str, str]:
    frequency = corpus.counts()[list(ALPHABET)].sum().sort_values(ascending=False, kind="stable")
    return {
        "هجائي": ALPHABET,
        "أبجد": "".join(ABJAD),
        "gorge vers lèvres": ARTICULATION,
        "fréquence décroissante": "".join(frequency.index),
    }


def precedences(openings) -> list[tuple[str, str]]:
    """Pairs (before, after) seen in an opening. Each pair counts once."""
    return sorted({p for o in openings for p in combinations(o, 2)})


def agreement(ranks: np.ndarray, pairs: np.ndarray) -> np.ndarray:
    """+1 when every pair follows the order, −1 when every pair goes against it."""
    return np.sign(ranks[..., pairs[:, 1]] - ranks[..., pairs[:, 0]]).mean(axis=-1)


def rank_test(known: dict[str, str], openings: list[str], rng, draws: int):
    """Scores of the orders, and those obtained by exchanging the ranks of the letters."""
    letters = [x for x in ALPHABET if any(x in o for o in openings)]
    ranks = np.array([[order.index(x) for x in letters] for order in known.values()])
    pairs = np.array([[letters.index(x) for x in p] for p in precedences(openings)])
    moved = rng.permuted(np.tile(np.arange(len(letters)), (draws, 1)), axis=1)
    return agreement(ranks, pairs), np.array([agreement(r[moved], pairs) for r in ranks])


def corrected(scores: np.ndarray, simulated: np.ndarray) -> np.ndarray:
    """p-value of each order, against the best order of each draw."""
    best = np.abs(simulated).max(axis=0)
    reached = best >= np.abs(scores)[:, None] - 1e-9
    return (1 + reached.sum(axis=1)) / (simulated.shape[1] + 1)
