"""Example of the `network` format."""

from collections import Counter
from itertools import combinations

from backend.formats import Lead, Measure, Network, NetworkGraph, Output

LEAD = Lead(
    title="Lettres qui s'ouvrent ensemble",
    hypothesis="Vue d'ensemble, sans hypothèse testée : deux lettres sont reliées quand elles figurent dans "
    "l'ouverture d'une même sourate.\n\n"
    "*Piste d'exemple : elle sert à vérifier l'outil.*",
    family="structure",
    origin="claude",
)


def compute(corpus, parameters) -> Output:
    presence, pairs = Counter(), Counter()
    for letters in corpus.openings.values():
        unique = sorted(set(letters))
        presence.update(unique)
        pairs.update(combinations(unique, 2))
    return Output(
        measures=[
            Measure("distinct_letters", len(presence)),
            Measure("distinct_pairs", len(pairs)),
        ],
        results=[
            Network(
                "associations",
                nodes=[{"id": letter, "weight": n} for letter, n in presence.items()],
                links=[{"source": a, "target": b, "weight": n} for (a, b), n in pairs.items()],
                charts=[NetworkGraph(title="Lettres présentes dans une même ouverture")],
            )
        ],
    )
