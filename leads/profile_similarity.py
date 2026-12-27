"""Do surahs that share opening letters have similar letter profiles?"""

import numpy as np

from backend.explore.own import Letters, alike, shared, similarity
from backend.formats import (
    Boxplot,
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
    Points,
    Scatter,
)

LEAD = Lead(
    title="Ressemblance : mêmes ouvertures, mêmes profils de lettres ?",
    hypothesis="Les lettres pourraient signaler une parenté sans être elles-mêmes plus fréquentes. "
    "On compare le **profil** des sourates (écart de chacune des 28 lettres, à longueur, période "
    "et ordre comparables).\n\n"
    "- **Ressemblance** : corrélation des profils de deux sourates.\n"
    "- **Score** : ressemblance des sourates à lettres communes, pondérée par la part de lettres "
    "partagées, moins celle de toutes les paires, sous la convention la moins favorable.\n"
    "- **Hasard** : ouvertures déplacées, les sourates voisines restant ensemble, car deux "
    "voisines se ressemblent déjà.\n\n"
    "La carte en deux dimensions garde les deux axes qui séparent le mieux les profils. Une des "
    "quatre pistes de l'élargissement : seuil de 1,25 %.",
    family="frequency",
    origin="claude",
    status="rejected",
    conclusion="Aucune parenté visible (exécution 38, 60 conventions) : score 0, p 100 %, car le "
    "sens de l'écart change selon la convention. Le contrôle (exécution 35) montre un test peu "
    "sensible : 55 % des effets cachés de 0,8 écart-type retrouvés, 11 % de ceux de 0,5.",
    parameters={"draws": 5000, "every_convention": True},
)
FAMILIES = {"الم": "الم", "الر": "الر", "حم": "حم", "": "sans lettres"}
STRONGEST = 40


def compute(corpus, parameters) -> Output:
    letters = Letters(corpus, parameters["every_convention"])
    found = letters.test(alike(letters.z), corpus.rng, parameters["draws"])
    codes = corpus.conventions if parameters["every_convention"] else [corpus.convention]
    profile = letters.z[:, :, codes.index(corpus.convention)]
    close = similarity(profile[:, :, None])[0]
    common = shared(letters.member[None])[0]
    openings = [corpus.openings.get(s, "") for s in letters.surahs]
    families = [FAMILIES.get(o, "autre ouverture") for o in openings]
    names = [f"{s}. {corpus.info.name_ar[s]}" for s in letters.surahs]
    having = [i for i, o in enumerate(openings) if o]

    left, size, _ = np.linalg.svd(profile - profile.mean(axis=0), full_matrices=False)
    spread = 100 * size**2 / (size**2).sum()
    order = [*FAMILIES.values()]
    order.insert(3, "autre ouverture")
    pairs = [(i, j) for a, i in enumerate(having) for j in having[a + 1 :]]
    labels = [f"{letters.surahs[i]} {openings[i]}" for i in having]
    strongest = sorted(pairs, key=lambda p: -close[p])[:STRONGEST]
    linked = {i for p in strongest for i in p}
    return Output(
        measures=[
            Measure("p_value", found.p_value),
            Measure("score", found.score),
            Measure("conventions", letters.z.shape[2]),
            Measure("map_share", spread[:2].sum(), unit="%"),
        ],
        results=[
            Points(
                "map",
                points=[
                    {
                        "x": left[i, 0] * size[0],
                        "y": left[i, 1] * size[1],
                        "label": names[i],
                        "group": families[i],
                    }
                    for i in sorted(range(len(names)), key=lambda i: order.index(families[i]))
                ],
                charts=[
                    Scatter(
                        title="Carte des sourates selon leur profil de lettres",
                        x_label=f"Axe 1 ({spread[0]:.0f} % des différences)",
                        y_label=f"Axe 2 ({spread[1]:.0f} %)",
                    )
                ],
            ),
            Matrix(
                "similarity",
                rows=labels,
                columns=labels,
                values=np.where(np.eye(len(having)) > 0, np.nan, close[np.ix_(having, having)]),
                charts=[Heatmap(title="Ressemblance des 29 sourates à lettres", midpoint=0)],
            ),
            Points(
                "pairs",
                points=[
                    {
                        "x": 100 * common[p],
                        "y": close[p],
                        "label": f"{names[p[0]]} – {names[p[1]]}",
                        "group": "même ouverture"
                        if openings[p[0]] == openings[p[1]]
                        else "lettres communes"
                        if common[p]
                        else "aucune lettre commune",
                    }
                    for p in pairs
                ],
                charts=[
                    Boxplot(
                        title="Ressemblance selon les lettres partagées", y_label="Corrélation"
                    ),
                    Scatter(
                        title="Lettres partagées et ressemblance des profils",
                        x_label="Lettres d'ouverture partagées (%)",
                        y_label="Corrélation",
                    ),
                ],
            ),
            Network(
                "closest",
                nodes=[
                    {"id": f"{letters.surahs[i]} {openings[i]}", "group": families[i]}
                    for i in having
                    if i in linked
                ],
                links=[
                    {
                        "source": f"{letters.surahs[i]} {openings[i]}",
                        "target": f"{letters.surahs[j]} {openings[j]}",
                        "weight": close[i, j],
                    }
                    for i, j in strongest
                ],
                charts=[
                    NetworkGraph(title=f"Les {STRONGEST} paires les plus ressemblantes"),
                    Chord(title=f"Les {STRONGEST} paires les plus ressemblantes, en cordes"),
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
