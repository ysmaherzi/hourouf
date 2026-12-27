"""Are the opening letters denser at the start of their surah?"""

import numpy as np

from backend.corpus.letters import ALPHABET
from backend.explore.own import Letters, pooled
from backend.formats import (
    Area,
    Distribution,
    Heatmap,
    Histogram,
    Lead,
    Line,
    Matrix,
    Measure,
    Output,
    Series,
)

LEAD = Lead(
    title="Position : les lettres d'ouverture se concentrent-elles au début ?",
    hypothesis="Les lettres annonceraient le passage qui les suit, et non toute la sourate. On "
    "coupe chaque sourate en dix tranches de mots, et on regarde la première.\n\n"
    "- **Écart** : occurrences de la lettre dans la première tranche, moins celles attendues si "
    "elle était répartie également, en écarts-types.\n"
    "- **Score** : somme sur les couples (sourate, lettre de son ouverture) ÷ racine du nombre de "
    "couples.\n"
    "- **Hasard** : ouvertures déplacées, les sourates qui se suivent restant ensemble.\n\n"
    "Lettres d'ouverture exclues du comptage. Seule la première tranche est testée ; les autres "
    "sont montrées. Une des quatre pistes de l'élargissement : seuil de 1,25 %.",
    family="frequency",
    origin="claude",
    status="rejected",
    conclusion="Aucune concentration dans la première tranche (exécution 39, 78 couples) : p 41 %.",
    parameters={"draws": 10000},
)
SLICES = 10


def compute(corpus, parameters) -> Output:
    letters = Letters(corpus, False)
    words = corpus.words[~corpus.words.opening]
    written = words.form.map(corpus.letters)
    counts = np.zeros((len(letters.surahs), SLICES, len(ALPHABET)))
    for i, surah in enumerate(letters.surahs):
        forms = written[words.surah == surah].tolist()
        for part, chunk in enumerate(np.array_split(np.array(forms, dtype=object), SLICES)):
            text = "".join(chunk)
            counts[i, part] = [text.count(x) for x in ALPHABET]
    totals = counts.sum(axis=1, keepdims=True)
    share = counts.sum(axis=2, keepdims=True) / counts.sum(axis=(1, 2), keepdims=True)
    expected = totals * share
    z = (counts - expected) / np.sqrt(np.maximum(expected * (1 - share), 1e-9))
    found = letters.test(pooled(z[:, 0, :, None]), corpus.rng, parameters["draws"])

    own = letters.member > 0
    having = np.flatnonzero(own.any(axis=1))
    # Average deviation in each slice, for the letters of the opening and for the others.
    chosen = np.array(
        [
            [z_s[:, o].mean(axis=1), z_s[:, ~o].mean(axis=1)]
            for z_s, o in zip(z[having], own[having], strict=True)
        ]
    )
    tenths = [f"{10 * k}–{10 * (k + 1)} %" for k in range(SLICES)]
    curves = {
        "ses lettres": chosen[:, 0].mean(axis=0),
        "les autres lettres": chosen[:, 1].mean(axis=0),
    }
    return Output(
        measures=[
            Measure("p_value", found.p_value),
            Measure("score", found.score),
            Measure("pairs", own.sum()),
        ],
        results=[
            Matrix(
                "slices",
                rows=[f"{letters.surahs[i]} {corpus.openings[letters.surahs[i]]}" for i in having],
                columns=tenths,
                values=chosen[:, 0],
                charts=[
                    Heatmap(
                        title="Écart des lettres d'ouverture, tranche par tranche",
                        x_label="Tranche de la sourate",
                        y_label="Sourate",
                        midpoint=0,
                    )
                ],
            ),
            Series(
                "average",
                x=tenths,
                series=curves,
                charts=[
                    Line(
                        title="Écart moyen selon la position dans la sourate",
                        x_label="Tranche de la sourate",
                        y_label="Écart",
                    ),
                    Area(
                        title="Écart moyen selon la position, en aires",
                        x_label="Tranche de la sourate",
                        y_label="Écart",
                    ),
                ],
            ),
            Distribution(
                "scores",
                draws=found.draws,
                observed=found.score,
                charts=[
                    Histogram(
                        title="Score obtenu en déplaçant les ouvertures au hasard",
                        x_label="Score",
                        y_label="Tirages",
                    )
                ],
            ),
        ],
    )
