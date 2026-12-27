"""Does the search find a hidden link, and stay silent when there is none?"""

import numpy as np

from backend.explore import Search, all_groups, read_values
from backend.explore.features import load_features
from backend.formats import Lead, Line, Measure, Output, Series

LEAD = Lead(
    title="Contrôle de l'exploration",
    hypothesis="Contrôle de l'outil, pas des lettres. On déplace les ouvertures au hasard, ce qui "
    "efface toute liaison réelle, puis on refait l'exploration.\n\n"
    "- **Sans liaison cachée**, elle doit se tromper dans environ 5 % des essais.\n"
    "- **Avec une liaison cachée**, elle doit la retrouver d'autant plus souvent que l'effet est "
    "fort et que le groupe compte de sourates.\n\n"
    "L'effet est exprimé en écarts-types de la propriété. Une seule convention est utilisée.",
    family="exploration",
    origin="claude",
    parameters={"trials": 100, "draws": 199, "min_letters": 1000},
)
EFFECTS = [0.5, 1.0, 1.5, 2.0, 3.0]
SIZES = {"2 ou 3 sourates": (2, 3), "4 à 8 sourates": (4, 8), "13 sourates ou plus": (13, 114)}


def compute(corpus, parameters) -> Output:
    trials, draws, rng = parameters["trials"], parameters["draws"], corpus.rng
    if not (1 <= trials <= 1000 and 19 <= draws <= 10_000):
        raise ValueError("essais entre 1 et 1 000, tirages entre 19 et 10 000")
    groups = all_groups(corpus)
    search = Search(corpus, groups, read_values(corpus, load_features()), parameters["min_letters"])

    def attempt(candidates, effect):
        """p-values corrected for the whole search, and the test where the link was hidden."""
        members = search.members[:, search.shuffle(rng, 1)[0]]
        i, j = rng.choice(candidates), rng.integers(len(search.columns))
        data = search.data.copy()
        data[:, j] += effect * data[:, j].std() * members[i]
        ready = search.prepare(data)
        size = np.abs(search.score(members, ready)) - 1e-9
        best = np.concatenate(
            [np.abs(z).max(axis=(1, 2)) for z in search.simulate(rng, draws, ready)]
        )
        return (1 + (best[:, None, None] >= size).sum(axis=0)) / (draws + 1), (i, j)

    everything = np.arange(len(groups))
    alarms = [attempt(everything, 0)[0].min() <= 0.05 for _ in range(5 * trials)]
    found = {}
    for name, (low, high) in SIZES.items():
        candidates = [i for i, g in enumerate(groups) if low <= len(g.surahs) <= high]
        found[name] = []
        for effect in EFFECTS:
            hits = [p[at] <= 0.05 for p, at in (attempt(candidates, effect) for _ in range(trials))]
            found[name].append(100 * np.mean(hits))
    return Output(
        measures=[
            Measure("false_alarms", 100 * np.mean(alarms), unit="%"),
            Measure("trials_without_link", len(alarms)),
        ],
        results=[
            Series(
                "detection",
                x=EFFECTS,
                series=found,
                charts=[
                    Line(
                        title="Liaisons cachées retrouvées, selon la taille du groupe",
                        x_label="Effet caché (écarts-types)",
                        y_label="Essais où la liaison est retrouvée",
                        unit="%",
                    )
                ],
            )
        ],
    )
