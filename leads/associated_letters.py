"""Example of the `network` format."""

from collections import Counter
from itertools import combinations

from backend.formats import Lead, Measure, Network, NetworkGraph, Output

LEAD = Lead(
    title="Letters that open together",
    hypothesis="Overview, no hypothesis tested: two letters are linked when they appear in the "
    "opening of the same surah.\n\n"
    "*Example lead: it is there to check the tool.*",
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
                charts=[NetworkGraph(title="Letters found in the same opening")],
            )
        ],
    )
