"""Do surahs that share opening letters stand together beyond what their length explains?"""

import numpy as np

from backend.formats import (
    Bubble,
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
from backend.horizons import FAMILIES, family
from backend.horizons.order import (
    common_letters,
    explanations,
    neighbours,
    order_test,
    simulate,
)

LEAD = Lead(
    title="Ordre du recueil : les mêmes lettres se suivent-elles ?",
    hypothesis="Les lettres auraient servi à **ranger** les sourates : celles qui ont les mêmes "
    "se suivraient, même quand leur longueur les séparerait. Goossens et Bauer, cités par "
    "Jeffery (*The Mystic Letters of the Koran*, 1924), lient les lettres à l'ordre des "
    "sourates.\n\n"
    "- **Score** : lettres communes entre chaque sourate et la suivante (lettres partagées ÷ "
    "lettres de l'une ou l'autre), additionnées sur les 113 voisinages.\n"
    "- **Hasard** : des recueils rangés par longueur, avec des écarts à cette règle aussi grands "
    "que dans le vrai, mais tirés au hasard ; puis la même chose en ajoutant la période et "
    "l'ordre de révélation. On garde la p la moins favorable.\n\n"
    "Le regroupement se voit à l'œil et il était connu : la question est seulement de savoir si "
    "la longueur suffit à l'expliquer. Un résultat positif ne dit pas si les lettres ont guidé "
    "le rangement, ou si un même classement plus ancien explique les deux.\n\n"
    "Une des six pistes « autres horizons » : seuil de 0,83 % (5 % divisés par six).",
    family="structure",
    origin="literature",
    status="kept",
    conclusion=(
        "**Oui, bien plus que la longueur ne l'explique** (exécution 50) : score de 15 "
        "entre voisines, contre 3,4 en moyenne dans les recueils tirés au hasard ; p "
        "0,005 %, le minimum possible avec 20 000 tirages. C'est le seul résultat de "
        "l'élargissement qui résiste à l'épreuve (exécution 55) : il tient sans الم, "
        "sans الر, sans حم, sans les autres ouvertures, et face à un hasard qui "
        "regroupe aussi des voisines.\n\nCe que cela ne dit pas : **pourquoi**. Les "
        "lettres ont pu guider le rangement, ou des groupes de sourates déjà "
        "constitués ont pu recevoir leurs lettres et rester ensemble. Le regroupement "
        "se voyait avant le calcul et il est connu depuis longtemps : c'est une "
        "mesure, pas une découverte."
    ),
    parameters={"draws": 20000},
)
DISTANCES = range(1, 21)


def compute(corpus, parameters) -> Output:
    draws, rng = parameters["draws"], corpus.rng
    common, known = common_letters(corpus), explanations(corpus)
    places = np.array(corpus.surahs, dtype=float)
    found = {n: order_test(places, k, common, rng, draws) for n, k in known.items()}
    worst = max(found, key=lambda n: found[n].p_value)

    real = np.argsort(places)
    drawn = {n: simulate(places, k, rng, 2000) for n, k in known.items()}
    by_distance = {
        "vrai recueil": [neighbours(common, real, d) for d in DISTANCES],
    } | {
        f"hasard : {n}": [neighbours(common, o, d).mean() for d in DISTANCES]
        for n, o in drawn.items()
    }
    openings = [corpus.openings.get(s, "") for s in corpus.surahs]
    length = known["longueur"][:, 1]
    having = [i for i, o in enumerate(openings) if o]
    labels = [f"{corpus.surahs[i]} {openings[i]}" for i in having]
    names = [f"{s}. {corpus.info.name_ar[s]}" for s in corpus.surahs]
    order = [*FAMILIES, "sans lettres"]
    points = [
        {
            "x": length[i],
            "y": corpus.surahs[i],
            "label": names[i],
            "group": family(o) if o else "sans lettres",
        }
        for i, o in enumerate(openings)
    ]
    return Output(
        measures=[
            Measure("p_value", found[worst].p_value),
            Measure("p_length", found["longueur"].p_value),
            Measure("p_length_and_period", found["longueur, période et révélation"].p_value),
            Measure("score", found[worst].score),
            Measure("score_by_chance", found[worst].draws.mean()),
        ],
        results=[
            Points(
                "places",
                points=sorted(points, key=lambda p: order.index(p["group"])),
                charts=[
                    Scatter(
                        title="Place des sourates dans le recueil et rang de longueur",
                        x_label="Rang de longueur (1 = la plus longue)",
                        y_label="Place dans le recueil",
                    )
                ],
            ),
            Matrix(
                "shared_letters",
                rows=labels,
                columns=labels,
                values=100 * common[np.ix_(having, having)],
                charts=[
                    Heatmap(title="Lettres partagées, dans l'ordre du recueil", unit="%"),
                    Bubble(title="Lettres partagées, dans l'ordre du recueil, en bulles"),
                ],
            ),
            Series(
                "by_distance",
                x=list(DISTANCES),
                series=by_distance,
                charts=[
                    Line(
                        title="Lettres communes selon la distance dans le recueil",
                        x_label="Distance (sourates)",
                        y_label="Lettres communes",
                    )
                ],
            ),
            *[
                Distribution(
                    name,
                    draws=found[n].draws,
                    observed=found[n].score,
                    charts=[
                        Histogram(
                            title=f"Lettres communes entre voisines, recueils tirés selon : {n}",
                            x_label="Score",
                            y_label="Tirages",
                        )
                    ],
                )
                for name, n in zip(("by_length", "by_length_and_period"), known, strict=True)
            ],
        ],
    )
