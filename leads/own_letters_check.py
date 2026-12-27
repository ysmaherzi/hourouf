"""Do the pooled tests find a hidden effect, and stay silent when there is none?"""

import numpy as np

from backend.explore.own import Letters, alike, pooled
from backend.formats import Lead, Line, Measure, Output, Series

LEAD = Lead(
    title="Contrôle des tests sur les lettres propres et la ressemblance",
    hypothesis="Contrôle de l'outil, pas des lettres. On déplace les ouvertures au hasard, ce qui "
    "efface tout lien réel, puis on refait les tests des pistes `own_letters` et "
    "`profile_similarity`.\n\n"
    "- **Sans effet caché**, ils doivent se tromper dans environ 5 % des essais.\n"
    "- **Avec un effet caché** (chaque lettre d'ouverture rendue plus fréquente dans ses "
    "sourates), ils doivent le retrouver au seuil de 1,25 %.\n\n"
    "Une seule convention. `letter_position` utilise le même calcul que `own_letters`.",
    family="frequency",
    origin="claude",
    parameters={"trials": 200, "draws": 199},
)
EFFECTS = [0.1, 0.2, 0.3, 0.5, 0.8, 1.2]


def compute(corpus, parameters) -> Output:
    trials, draws, rng = parameters["trials"], parameters["draws"], corpus.rng
    if not (1 <= trials <= 2000 and 99 <= draws <= 10_000):
        raise ValueError("essais entre 1 et 2 000, tirages entre 99 et 10 000")
    letters = Letters(corpus, False)
    member, z = letters.member, letters.z
    tests = {"lettres propres": pooled, "ressemblance": alike}

    def rate(effect, number, level):
        hits = np.zeros(len(tests))
        for _ in range(number):
            letters.member = member[letters.search.shuffle(rng, 1)[0]]
            changed = z + effect * letters.member[:, :, None]
            hits += [
                letters.test(build(changed), rng, draws).p_value <= level
                for build in tests.values()
            ]
        return 100 * hits / number

    alarms = rate(0, 5 * trials, 0.05)
    found = np.array([rate(effect, trials, 0.0125) for effect in EFFECTS])
    return Output(
        measures=[
            Measure("false_alarms_own", alarms[0], unit="%"),
            Measure("false_alarms_similarity", alarms[1], unit="%"),
            Measure("trials_without_link", 5 * trials),
        ],
        results=[
            Series(
                "detection",
                x=EFFECTS,
                series=dict(zip(tests, found.T, strict=True)),
                charts=[
                    Line(
                        title="Effets cachés retrouvés",
                        x_label="Effet caché (écarts-types)",
                        y_label="Essais où l'effet est retrouvé",
                        unit="%",
                    )
                ],
            )
        ],
    )
