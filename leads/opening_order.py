"""Do the letters inside each opening follow a known order?"""

import numpy as np

from backend.formats import (
    Chord,
    Distribution,
    Heatmap,
    Histogram,
    Lead,
    Matrix,
    Measure,
    Network,
    NetworkGraph,
    Output,
    Parallel,
    Table,
    TableView,
)
from backend.horizons import check_draws
from backend.horizons.ranks import agreement, orders, precedences

LEAD = Lead(
    title="Ordre interne : les lettres d'une ouverture sont-elles rangées ?",
    hypothesis="Les lettres d'une ouverture suivraient un ordre "
    "connu.\n\n"
    "- **Ordres** : هجائي, أبجد, de la gorge aux lèvres (ordre attribué à سيبويه, saisi sans "
    "source vérifiée), et de la plus fréquente à la moins fréquente.\n"
    "- **Couples** : chaque « telle lettre avant telle autre » vu dans une ouverture compte une "
    "seule fois, car الم est contenu dans المص et المر.\n"
    "- **Score** : +1 si tous les couples suivent l'ordre, −1 si tous vont à l'inverse. Les deux "
    "sens comptent.\n"
    "- **Hasard** : rangs échangés entre les 14 lettres. **p corrigée** : comparée au meilleur des "
    "quatre ordres de chaque tirage.\n\n"
    "Une des six pistes « autres horizons » : seuil de 0,83 % (5 % divisés par six).",
    family="structure",
    origin="claude",
    status="proposed",
    conclusion=(
        "**Sous le seuil, mais fragile** (exécution 49) : l'ordre أبجد est suivi par "
        "29 couples de lettres sur 34, p corrigée 0,72 %. Les trois autres ordres ne "
        "donnent rien. À l'épreuve (exécution 55), p corrigée 6 % sans la seule "
        "ouverture حمعسق et 8 % sans les deux ouvertures en حم. Rien n'est donc établi "
        ": 11 ouvertures différentes sont trop peu pour trancher."
    ),
    parameters={"draws": 50000},
)


def compute(corpus, parameters) -> Output:
    draws, rng = parameters["draws"], corpus.rng
    check_draws(draws)
    letters = corpus.opening_letters
    openings = [o for o in dict.fromkeys(corpus.openings.values()) if len(o) > 1]
    known = orders(corpus)
    ranks = np.array([[order.index(x) for x in letters] for order in known.values()])

    def places(pairs):
        return np.array([[letters.index(x) for x in p] for p in pairs])

    pairs = precedences(openings)
    scores = agreement(ranks, places(pairs))
    moved = rng.permuted(np.tile(np.arange(len(letters)), (draws, 1)), axis=1)
    simulated = np.array([agreement(r[moved], places(pairs)) for r in ranks])
    best = np.abs(simulated).max(axis=0)
    size = np.abs(scores)[:, None] - 1e-9
    alone = (1 + (np.abs(simulated) >= size).sum(axis=1)) / (draws + 1)
    corrected = (1 + (best >= size).sum(axis=1)) / (draws + 1)

    before = np.full((len(letters),) * 2, np.nan)
    for a, b in places(pairs):
        before[a, b] = sum(
            letters[a] in o and letters[b] in o and o.index(letters[a]) < o.index(letters[b])
            for o in corpus.openings.values()
        )
    return Output(
        measures=[
            Measure("p_corrected", corrected.min()),
            Measure("best_score", np.abs(scores).max()),
            Measure("letter_pairs", len(pairs)),
            Measure("tests", len(known)),
        ],
        results=[
            Matrix(
                "agreement",
                rows=openings,
                columns=list(known),
                values=[agreement(ranks, places(precedences([o]))) for o in openings],
                charts=[
                    Heatmap(title="Chaque ouverture face à chaque ordre", midpoint=0),
                    Parallel(title="Chaque ouverture face à chaque ordre, en parallèle"),
                ],
            ),
            Matrix(
                "before",
                rows=letters,
                columns=letters,
                values=before,
                charts=[
                    Heatmap(
                        title="Sourates où une lettre en précède une autre",
                        x_label="Lettre qui suit",
                        y_label="Lettre qui précède",
                    )
                ],
            ),
            Network(
                "precedences",
                nodes=[{"id": x} for x in letters if any(x in p for p in pairs)],
                links=[
                    {"source": a, "target": b, "weight": before[letters.index(a), letters.index(b)]}
                    for a, b in pairs
                ],
                charts=[
                    NetworkGraph(title="Lettres qui se suivent dans une ouverture"),
                    Chord(title="Lettres qui se suivent dans une ouverture, en cordes"),
                ],
            ),
            Table(
                "tests",
                columns=["Ordre", "Score", "p seule", "p corrigée"],
                rows=[list(r) for r in zip(known, scores, alone, corrected, strict=True)],
                charts=[TableView(title="Les quatre ordres testés")],
            ),
            Distribution(
                "best_by_chance",
                draws=best,
                observed=np.abs(scores).max(),
                bins=30,
                charts=[
                    Histogram(
                        title="Meilleur accord avec des rangs échangés",
                        x_label="Score",
                        y_label="Tirages",
                    )
                ],
            ),
        ],
    )
