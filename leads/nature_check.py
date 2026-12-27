"""Do the searches on nature stay silent without a link, and find a hidden one?"""

import numpy as np

from backend.formats import Lead, Line, Measure, Output, Series
from backend.nature.letters import letter_scan, surah_scan

LEAD = Lead(
    title="Contrôle des recherches sur la nature",
    hypothesis="Contrôle de l'outil. On remplace les listes de la nature par des listes inventées "
    "de même régularité, puis on refait la recherche.\n\n"
    "- **Sans liaison cachée**, elle doit se tromper dans 5 % des essais au plus.\n"
    "- **Avec une liaison cachée**, on mesure à partir de quelle taille elle la retrouve. "
    "L'effet est en écarts-types de la propriété, pour un écart-type du groupe de lettres.",
    family="nature",
    origin="claude",
    parameters={"trials": 200, "draws": 199},
)
EFFECTS = [0.0, 0.5, 1.0, 1.5, 2.0, 3.0]


def compute(corpus, parameters) -> Output:
    trials, draws, rng = parameters["trials"], parameters["draws"], corpus.rng
    if not 1 <= trials <= 1000:
        raise ValueError("essais entre 1 et 1 000")
    measures, curves = [], {}
    for title, name, build in (
        ("sourates", "surahs", surah_scan),
        ("lettres", "letters", letter_scan),
    ):
        scan = build(corpus)[0]
        spread = scan.targets - scan.targets.mean(axis=1, keepdims=True)
        spread /= spread.std(axis=1, keepdims=True)
        real, curves[title] = scan.data, []
        for effect in EFFECTS:
            hits, alarms = [], []
            for _ in range(trials):
                scan.data = real
                lists = scan.random_lists(rng)
                part = rng.integers(len(lists))
                i, j = rng.integers(len(spread)), rng.integers(lists[part].shape[1])
                column = lists[part][:, j]
                lists[part][:, j] = column + effect * column.std() * spread[i]
                scan.data = lists
                found = scan.run(rng, draws)
                at = j + sum(x.shape[1] for x in lists[:part])
                hits.append(found.p_corrected[i, at] <= 0.05)
                alarms.append([p.min() <= 0.05 for p in (*found.p_by_chance, found.p_corrected)])
            if effect == 0:
                moved, _, both = 100 * np.mean(alarms, axis=0)
                measures += [
                    Measure(f"false_alarms_{name}", both, unit="%"),
                    Measure(f"false_alarms_{name}_moved_only", moved, unit="%"),
                ]
            curves[title].append(100 * np.mean(hits))
        scan.data = real
    return Output(
        measures=measures,
        results=[
            Series(
                "detection",
                x=EFFECTS,
                series=curves,
                charts=[
                    Line(
                        title="Liaisons cachées retrouvées",
                        x_label="Effet caché (écarts-types)",
                        y_label="Essais où la liaison est retrouvée",
                        unit="%",
                    )
                ],
            )
        ],
    )
