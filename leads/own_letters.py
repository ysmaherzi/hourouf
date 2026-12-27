"""Do surahs contain more of their own opening letters? One test for all letters together."""

import numpy as np

from backend.corpus.letters import ALPHABET
from backend.explore.own import Letters, least_favourable, pooled
from backend.formats import (
    Boxplot,
    Density,
    Distribution,
    Heatmap,
    Histogram,
    Lead,
    Matrix,
    Measure,
    Output,
    Points,
    Ranking,
    Scatter,
    Series,
)

LEAD = Lead(
    title="Lettres propres : une sourate contient-elle plus de ses propres lettres ?",
    hypothesis="L'exploration teste chaque lettre à part, avec peu de sourates chaque fois. Ici, "
    "**un seul test réunit tous les couples** (sourate, lettre de son ouverture) : un effet faible "
    "mais général deviendrait visible.\n\n"
    "- **Écart** : part de la lettre dans la sourate, à longueur, période et ordre de révélation "
    "comparables, en écarts-types.\n"
    "- **Score** : somme des écarts sur les couples ÷ racine du nombre de couples, sous la "
    "convention la moins favorable. Lettres d'ouverture exclues du comptage.\n"
    "- **Hasard** : ouvertures déplacées, les sourates qui se suivent restant ensemble.\n\n"
    "Quatre pistes élargissent la recherche (`own_letters`, `profile_similarity`, "
    "`letter_position`, `letter_choice`) : une seule ne compte que si sa p est sous 1,25 % "
    "(5 % divisés par quatre).",
    family="frequency",
    origin="literature",
    status="rejected",
    conclusion="Aucun effet (exécution 45, 78 couples, 60 conventions) : p 28 %. La part de la "
    "lettre dépasse la moyenne attendue dans 46 % des couples. Le contrôle (exécution 35) retrouve "
    "97 % des effets cachés d'un demi-écart-type et 67 % de ceux de 0,3 : un effet plus faible a "
    "pu échapper.",
    parameters={"draws": 10000, "every_convention": True},
)


def compute(corpus, parameters) -> Output:
    letters = Letters(corpus, parameters["every_convention"])
    found = letters.test(pooled(letters.z), corpus.rng, parameters["draws"])
    z, own = least_favourable(letters.z), letters.member > 0
    shown = [ALPHABET.index(x) for x in corpus.opening_letters]
    share = corpus.counts()[list(ALPHABET)].div(corpus.totals(), axis=0).loc[letters.surahs] * 100
    others = {x: share[x][~own[:, i]].mean() for i, x in enumerate(ALPHABET)}
    names = [corpus.info.name_ar[s] for s in letters.surahs]
    pairs = [
        {
            "x": others[ALPHABET[j]],
            "y": share.iat[i, j],
            "label": f"{ALPHABET[j]} · {letters.surahs[i]}. {names[i]}",
            "group": "part observée",
        }
        for i, j in np.argwhere(own)
    ]
    by_letter = np.array([[z[own[:, i], j].mean() for j in shown] for i in shown])
    return Output(
        measures=[
            Measure("p_value", found.p_value),
            Measure("score", found.score),
            Measure("pairs", own.sum()),
            Measure("pairs_above_average", 100 * (z[own] > 0).mean(), unit="%"),
            Measure("conventions", letters.z.shape[2]),
        ],
        results=[
            Matrix(
                "by_letter",
                rows=corpus.opening_letters,
                columns=corpus.opening_letters,
                values=by_letter,
                charts=[
                    Heatmap(
                        title="Écart moyen de chaque lettre, selon la lettre d'ouverture",
                        x_label="Lettre comptée",
                        y_label="Lettre d'ouverture",
                        midpoint=0,
                    )
                ],
            ),
            Points(
                "pairs",
                points=pairs,
                charts=[
                    Scatter(
                        title="Part de la lettre dans sa sourate, face aux autres sourates",
                        x_label="Part moyenne ailleurs (%)",
                        y_label="Part dans la sourate (%)",
                    )
                ],
            ),
            Points(
                "deviations",
                points=[
                    {
                        "x": letters.surahs[i],
                        "y": z[i, j],
                        "label": f"{ALPHABET[j]} · {letters.surahs[i]}. {names[i]}",
                        "group": "ses lettres" if own[i, j] else "les autres lettres",
                    }
                    for i, j in sorted(np.ndindex(z.shape), key=lambda at: not own[at])
                    if own[i].any()
                ],
                charts=[
                    Boxplot(title="Écart des lettres dans les 29 sourates", y_label="Écart"),
                    Density(
                        title="Écart des lettres, sourate par sourate",
                        x_label="Sourate",
                        y_label="Écart",
                    ),
                ],
            ),
            Series(
                "own_deviation",
                x=corpus.opening_letters,
                y=np.diag(by_letter),
                charts=[
                    Ranking(
                        title="Écart moyen de la lettre dans les sourates qu'elle ouvre",
                        y_label="Écart (écarts-types)",
                    )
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
