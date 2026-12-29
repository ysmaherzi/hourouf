"""Do the names of the opening letters rhyme with the verses that follow?"""

import numpy as np

from backend.formats import (
    Boxplot,
    Distribution,
    Heatmap,
    Histogram,
    Lead,
    Line,
    Matrix,
    Measure,
    Output,
    Points,
    Scatter,
    Series,
)
from backend.horizons.rhyme import CLOSERS, FIRST_VERSES, NAMES, Rhymes, match

LEAD = Lead(
    title="Rime : le nom des lettres rime-t-il avec les versets ?",
    hypothesis="Les lettres se prononcent par leur nom : ميم، نون، صاد. Selon Stewart (cité par "
    "Wikipédia, *Muqatta'at*), elles donneraient la **rime** et le rythme de ce qui suit.\n\n"
    "- **Rime** : la dernière voyelle et la dernière consonne entendues en s'arrêtant à la fin du "
    "verset. ī et ū riment ensemble, م et ن aussi.\n"
    "- **Accord** : un demi-point pour la voyelle, un demi-point pour la consonne, entre le nom de "
    "la dernière lettre de l'ouverture et chaque verset.\n"
    f"- **Score** : accord moyen des 29 sourates, sur les {FIRST_VERSES} premiers versets, puis sur "
    "toute la sourate ; on garde le plus faible. Les versets faits de lettres seules ne comptent "
    "pas.\n"
    "- **Hasard** : ouvertures échangées entre les 29 sourates, celles qui se suivent restant "
    "ensemble. La rime en ـين et ـون domine partout : seul un accord **plus fort qu'avec "
    "l'ouverture d'une autre sourate** compte.\n\n"
    "Une des six pistes « autres horizons » : seuil de 0,83 % (5 % divisés par six).",
    family="phonetics",
    origin="literature",
    status="proposed",
    conclusion=(
        "**Sous le seuil, mais fragile** (exécution 51) : accord de 62 %, contre 49 % "
        "en échangeant les ouvertures ; p 0,53 %. L'accord vient surtout de ص (sourate "
        "38), de طه et de كهيعص, qui ne riment pas en ـين ou ـون comme les autres. À "
        "l'inverse, les cinq sourates الر devraient rimer en ـا et ne le font que "
        "rarement. À l'épreuve (exécution 55) : p 1,9 % sans la seule sourate 38, et 10 "
        "% avec les seuls groupes الم, الر et حم. Rien n'est donc établi."
    ),
    parameters={"draws": 20000},
)
SHOWN = 30


def compute(corpus, parameters) -> Output:
    rhymes = Rhymes(corpus)
    found = rhymes.test(rhymes.values, rhymes.members, corpus.rng, parameters["draws"])
    own = np.argmax(rhymes.members, axis=1)
    openings = [corpus.openings[s] for s in rhymes.surahs]
    labels = [f"{s} {o}" for s, o in zip(rhymes.surahs, openings, strict=True)]
    names = [f"{x} : {NAMES[x][0]} + {NAMES[x][1] or '(ouverte)'}" for x in CLOSERS]
    other = [np.delete(rhymes.values[i, :, 1], own[i]).mean() for i in range(len(own))]
    words = corpus.words
    apart = {s: words[(words.surah == s) & (words.verse == 1)].opening.all() for s in rhymes.surahs}
    along = []
    for verse in range(SHOWN):
        kept = [i for i, s in enumerate(rhymes.surahs) if len(rhymes.endings[s]) > verse]
        ends = [rhymes.endings[rhymes.surahs[i]][verse] for i in kept]
        along.append(
            [
                100
                * np.mean(
                    [match(e, NAMES[CLOSERS[own[i]]]) for e, i in zip(ends, kept, strict=True)]
                ),
                100 * np.mean([match(e, NAMES[CLOSERS[j]]) for e in ends for j in own]),
            ]
        )
    along = np.array(along)
    return Output(
        measures=[
            Measure("p_value", found.p_value),
            Measure("score", 100 * found.score, unit="%"),
            Measure("score_by_chance", 100 * found.draws.mean(), unit="%"),
        ],
        results=[
            *[
                Matrix(
                    name,
                    rows=labels,
                    columns=names,
                    values=100 * rhymes.values[:, :, way],
                    charts=[
                        Heatmap(
                            title=f"Accord entre la rime et le nom des lettres, {where}",
                            x_label="Dernière lettre de l'ouverture",
                            unit="%",
                        )
                    ],
                )
                for way, name, where in (
                    (0, "first_verses", f"{FIRST_VERSES} premiers versets"),
                    (1, "whole_surah", "sourate entière"),
                )
            ],
            Points(
                "own_and_others",
                points=[
                    {
                        "x": 100 * other[i],
                        "y": 100 * rhymes.values[i, own[i], 1],
                        "label": labels[i],
                        "group": "lettres seules dans le verset 1"
                        if apart[s]
                        else "lettres suivies de mots",
                    }
                    for i, s in enumerate(rhymes.surahs)
                ],
                charts=[
                    Scatter(
                        title="Accord avec ses lettres, face aux autres lettres",
                        x_label="Accord moyen avec les autres lettres (%)",
                        y_label="Accord avec ses lettres (%)",
                    ),
                    Boxplot(title="Accord selon la place des lettres", y_label="Accord (%)"),
                ],
            ),
            Series(
                "along",
                x=list(range(1, SHOWN + 1)),
                series={"ses lettres": along[:, 0], "lettres d'une autre sourate": along[:, 1]},
                charts=[
                    Line(
                        title="Accord verset après verset",
                        x_label="Verset après les lettres",
                        y_label="Accord moyen",
                        unit="%",
                    )
                ],
            ),
            Distribution(
                "scores",
                draws=100 * found.draws,
                observed=100 * found.score,
                charts=[
                    Histogram(
                        title="Accord obtenu en échangeant les ouvertures",
                        x_label="Accord moyen (%)",
                        y_label="Tirages",
                    )
                ],
            ),
        ],
    )
