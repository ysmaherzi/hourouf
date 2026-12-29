"""Do words in a row spell the opening with their initials?"""

import numpy as np

from backend.formats import (
    Boxplot,
    Bubble,
    Distribution,
    Heatmap,
    Histogram,
    Lead,
    Matrix,
    Measure,
    Output,
    Passages,
    PassagesView,
    Points,
    Ranking,
    Series,
)
from backend.horizons.initials import Initials, initials, occurrences

LEAD = Lead(
    title="Acronymes : des mots qui se suivent épellent-ils l'ouverture ?",
    hypothesis="Les lettres seraient des **abréviations**, idée ancienne rapportée par Jeffery "
    "(*The Mystic Letters of the Koran*, 1924, à propos de Goossens et Bauer). Une abréviation de "
    "phrase laisserait une trace : dans la sourate, des mots qui se suivent auraient pour "
    "initiales الم, طسم...\n\n"
    "- **Taux** : suites de mots dont les initiales épellent l'ouverture, pour 1 000 mots. "
    "Initiale écrite, puis initiale sans l'article ال.\n"
    "- **Écart** : ce taux dans la sourate, à longueur, période et ordre de révélation "
    "comparables, en écarts-types.\n"
    "- **Score** : somme des écarts sur les sourates ÷ racine de leur nombre ; on garde la lecture "
    "des initiales la moins favorable.\n"
    "- **Hasard** : ouvertures déplacées, les sourates qui se suivent restant ensemble.\n\n"
    "Les ouvertures d'une seule lettre (ص ق ن) sont écartées. Une abréviation dont la phrase "
    "n'est pas dans la sourate échappe à ce test. Une des six pistes « autres horizons » : seuil "
    "de 0,83 % (5 % divisés par six).",
    family="text",
    origin="literature",
    status="rejected",
    conclusion=(
        "Aucun acronyme (exécution 52) : 19 suites trouvées dans 26 sourates, pas plus "
        "qu'ailleurs ; p 52 %. Le contrôle (exécution 54) retrouve 57 % des effets "
        "cachés d'un demi-écart-type et 99 % de ceux de 0,8. Il donne aussi 7,6 % de "
        "fausses alertes pour 5 % attendus : ce test est un peu trop indulgent, ce qui "
        "ne change rien à un résultat nul."
    ),
    parameters={"draws": 10000},
)
PASSAGES = 60


def compute(corpus, parameters) -> Output:
    found_in = Initials(corpus)
    found = found_in.test(found_in.z, found_in.members, corpus.rng, parameters["draws"])
    least = found_in.z.min(axis=2)
    own = found_in.members > 0
    having = np.flatnonzero(own.any(axis=1))
    openings = found_in.openings
    names = [f"{found_in.surahs[i]} {openings[np.argmax(own[i])]}" for i in having]
    words, written, _ = initials(corpus)
    passages, total = [], 0
    for i in having:
        surah, opening = found_in.surahs[i], openings[np.argmax(own[i])]
        chosen = words[words.surah == surah]
        for start in occurrences("".join(written[chosen.index]), opening):
            total += 1
            run = chosen.iloc[start : start + len(opening)]
            passages += [
                {
                    "text": corpus.text,
                    "surah": surah,
                    "verse": int(verse),
                    "words": part.position.tolist(),
                }
                for verse, part in run.groupby("verse")
            ]
    return Output(
        measures=[
            Measure("p_value", found.p_value),
            Measure("score", found.score),
            Measure("occurrences", total),
            Measure("surahs_involved", len(having)),
        ],
        results=[
            Matrix(
                "deviations",
                rows=names,
                columns=openings,
                values=least[having],
                charts=[
                    Heatmap(
                        title="Écart du taux d'initiales, sourate par ouverture",
                        x_label="Ouverture épelée",
                        midpoint=0,
                    )
                ],
            ),
            Matrix(
                "rates",
                rows=names,
                columns=openings,
                values=[
                    [
                        found_in.rates[o][corpus.surahs.index(found_in.surahs[i]), 0]
                        for o in openings
                    ]
                    for i in having
                ],
                charts=[Bubble(title="Suites de mots épelant l'ouverture, pour 1 000 mots")],
            ),
            Series(
                "own",
                x=names,
                y=[least[i][own[i]][0] for i in having],
                charts=[
                    Ranking(
                        title="Écart de chaque sourate pour sa propre ouverture",
                        y_label="Écart (écarts-types)",
                    )
                ],
            ),
            Points(
                "own_and_others",
                points=[
                    {
                        "x": found_in.surahs[i],
                        "y": least[i, j],
                        "label": f"{openings[j]} · {found_in.surahs[i]}",
                        "group": "son ouverture" if own[i, j] else "une autre ouverture",
                    }
                    for i in having
                    for j in range(len(openings))
                ],
                charts=[Boxplot(title="Écart, pour son ouverture et les autres", y_label="Écart")],
            ),
            Passages(
                "examples",
                passages=passages[:PASSAGES],
                charts=[PassagesView(title=f"Suites trouvées (les {PASSAGES} premières)")],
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
