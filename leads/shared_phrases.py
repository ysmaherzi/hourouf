"""Do surahs that share opening letters share more phrases?"""

from collections import Counter

import numpy as np

from backend.formats import (
    Boxplot,
    Chord,
    Density,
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
    Table,
    TableView,
)
from backend.horizons import family
from backend.horizons.phrases import Phrases, shared

LEAD = Lead(
    title="Formules : mêmes lettres, mêmes phrases ?",
    hypothesis="Les sourates de mêmes lettres viendraient d'un même ensemble et partageraient des "
    "**formules**. Jeffery (*The Mystic Letters of the Koran*, 1924) rapporte cette idée pour "
    "الر et طسم (Goossens, Bauer).\n\n"
    "- **Formule** : trois mots de suite, comparés par leurs lettres ; une formule rare compte "
    "davantage.\n"
    "- **Proximité** de deux sourates : formules communes, à longueur, période, ordre de "
    "révélation et distance dans le recueil comparables, en écarts-types.\n"
    "- **Score** : proximité moyenne des sourates à lettres communes, pondérée par la part de "
    "lettres partagées. Mesuré sur la sourate entière, puis **sans ses cinq premiers versets**, "
    "car les débuts se ressemblent (« تلك آيات الكتاب ») ; on garde le plus faible.\n"
    "- **Hasard** : ouvertures déplacées parmi toutes les sourates, puis parmi les 29 seulement ; "
    "les sourates qui se suivent restent ensemble. On garde la p la moins favorable.\n\n"
    "Une des six pistes « autres horizons » : seuil de 0,83 % (5 % divisés par six).",
    family="text",
    origin="literature",
    status="proposed",
    conclusion=(
        "**Sous le seuil, mais fragile** (exécution 53) : p 0,31 %. Le résultat reste "
        "sans les paires voisines (p 0,2 %), mais ne tient pas à l'épreuve (exécution "
        "55) : p 7,5 % sans الم et 19 % sans les ouvertures hors الم, الر et حم. Rien "
        "n'est donc établi. Le contrôle (exécution 54) ne retrouve que 45 % des effets "
        "cachés de 0,8 écart-type : retirer un groupe peut aussi effacer un effet réel."
    ),
    parameters={"draws": 10000},
)
STRONGEST = 40


def compute(corpus, parameters) -> Output:
    phrases = Phrases(corpus)
    among_all, among_own = phrases.test(
        phrases.close, phrases.members, corpus.rng, parameters["draws"]
    )
    least = phrases.close.min(axis=0)
    common = shared(phrases.members[None])[0]
    openings = [corpus.openings.get(s, "") for s in phrases.surahs]
    having = [i for i, o in enumerate(openings) if o]
    labels = {i: f"{phrases.surahs[i]} {openings[i]}" for i in having}
    pairs = [(i, j) for a, i in enumerate(having) for j in having[a + 1 :]]

    def kind(i, j):
        if openings[i] == openings[j]:
            return "même ouverture"
        return "lettres communes" if common[i, j] else "aucune lettre commune"

    strongest = sorted(pairs, key=lambda p: -phrases.raw[p])[:STRONGEST]
    linked = {i for p in strongest for i in p}
    sets = {i: set(phrases.phrases[phrases.surahs[i]]) for i in range(len(openings))}
    spread = Counter(p for one in sets.values() for p in one)
    # Phrases found in at least two surahs of one opening, the rarest elsewhere first.
    typical = []
    for opening in dict.fromkeys(o for o in openings if openings.count(o) > 1):
        members = [i for i in having if openings[i] == opening]
        inside = Counter(p for i in members for p in sets[i])
        best = sorted(
            (p for p, n in inside.items() if n > 1), key=lambda p: (spread[p] / inside[p] ** 2, p)
        )
        typical += [
            [opening, " ".join(p), inside[p], len(members), spread[p] - inside[p]]
            for p in best[:15]
        ]
    return Output(
        measures=[
            Measure("p_value", max(among_all.p_value, among_own.p_value)),
            Measure("p_among_all", among_all.p_value),
            Measure("p_among_own", among_own.p_value),
            Measure("score", among_all.score),
            Measure("phrases", len(spread)),
        ],
        results=[
            Matrix(
                "closeness",
                rows=list(labels.values()),
                columns=list(labels.values()),
                values=np.where(np.eye(len(having)) > 0, np.nan, least[np.ix_(having, having)]),
                charts=[
                    Heatmap(title="Proximité des formules des 29 sourates à lettres", midpoint=0)
                ],
            ),
            Points(
                "pairs",
                points=[
                    {
                        "x": 100 * common[p],
                        "y": least[p],
                        "label": f"{labels[p[0]]} – {labels[p[1]]}",
                        "group": kind(*p),
                    }
                    for p in pairs
                ],
                charts=[
                    Boxplot(title="Proximité selon les lettres partagées", y_label="Proximité"),
                    Density(
                        title="Lettres partagées et proximité des formules",
                        x_label="Lettres d'ouverture partagées (%)",
                        y_label="Proximité",
                    ),
                    Scatter(
                        title="Lettres partagées et proximité des formules, paire par paire",
                        x_label="Lettres d'ouverture partagées (%)",
                        y_label="Proximité",
                    ),
                ],
            ),
            Network(
                "closest",
                nodes=[
                    {"id": labels[i], "group": family(openings[i])} for i in having if i in linked
                ],
                links=[
                    {"source": labels[i], "target": labels[j], "weight": 100 * phrases.raw[i, j]}
                    for i, j in strongest
                ],
                charts=[
                    NetworkGraph(title=f"Les {STRONGEST} paires aux formules les plus proches"),
                    Chord(title=f"Les {STRONGEST} paires aux formules les plus proches, en cordes"),
                ],
            ),
            Table(
                "typical",
                columns=["Ouverture", "Formule", "Sourates du groupe", "sur", "Autres sourates"],
                rows=typical,
                charts=[TableView(title="Formules communes à une même ouverture")],
            ),
            *[
                Distribution(
                    name,
                    draws=found.draws,
                    observed=found.score,
                    charts=[
                        Histogram(
                            title=f"Score obtenu en déplaçant les ouvertures parmi {where}",
                            x_label="Score",
                            y_label="Tirages",
                        )
                    ],
                )
                for name, found, where in (
                    ("among_all", among_all, "toutes les sourates"),
                    ("among_own", among_own, "les 29 sourates"),
                )
            ],
        ],
    )
