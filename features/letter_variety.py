import numpy as np
import pandas as pd

from backend.corpus.letters import ALPHABET
from backend.explore.features import Feature

FEATURE = Feature(
    title="Variété des lettres",
    rationale="Si les ouvertures annoncent quelques lettres dominantes, les lettres de ces "
    "sourates seraient réparties moins également : entropie plus basse, trois lettres les plus "
    "courantes plus présentes.",
    family="frequency",
    origin="claude",
    every_convention=True,
)


def compute(corpus):
    counts = corpus.counts()[list(ALPHABET)]
    share = counts.div(counts.sum(axis=1), axis=0).to_numpy()
    entropy = -(share * np.log2(np.where(share > 0, share, 1))).sum(axis=1)
    top = 100 * np.sort(share, axis=1)[:, -3:].sum(axis=1)
    return pd.DataFrame(
        {"entropie": entropy, "trois lettres les plus courantes": top}, index=counts.index
    )
