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
