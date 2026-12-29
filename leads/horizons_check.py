"""Do the tests of the "other horizons" find a hidden effect, and stay silent without one?"""

import numpy as np

from backend.explore import blocks
from backend.formats import Heatmap, Lead, Line, Matrix, Measure, Output, Series
from backend.horizons.initials import Initials
from backend.horizons.order import common_letters, explanations, order_test, simulate
from backend.horizons.phrases import Phrases, shared
from backend.horizons.rhyme import Rhymes

LEAD = Lead(
    title="Contrôle des tests « autres horizons »",
    hypothesis="Contrôle de l'outil, pas des lettres, pour les quatre pistes qui déplacent des "
    "ouvertures ou des sourates (`mushaf_order`, `shared_phrases`, `opening_rhyme`, `acronyms`). "
    "Les deux autres comparent à une loi exacte ou à des rangs échangés.\n\n"
    "- **Sans effet caché** : ouvertures déplacées, ou recueil tiré au hasard autour de l'ordre "
    "de longueur. Chaque test doit se tromper dans environ 5 % des essais au plus.\n"
    "- **Avec un effet caché**, il doit le retrouver au seuil de 0,83 %. L'effet est en "
    "écarts-types ; pour l'ordre du recueil, c'est la part du chemin que chaque sourate fait vers "
    "la place moyenne de son groupe.",
    family="structure",
    origin="claude",
    status="proposed",
    conclusion=(
        "Fausses alertes (exécution 54, 500 essais) : 3,6 % pour l'ordre du recueil, "
        "1,2 % pour les formules, 4,4 % pour la rime, 7,6 % pour les acronymes, pour 5 "
        "% attendus. Seul le test des acronymes est un peu trop indulgent.\n\nLes tests "
        "sont **peu sensibles** : un effet caché de 0,8 est retrouvé dans 45 % des "
        "essais pour les formules, 44 % pour la rime et 23 % pour l'ordre du recueil. "
        "Un effet moyen a pu échapper."
    ),
    parameters={"trials": 100, "draws": 239},
)
EFFECTS = [0.1, 0.2, 0.3, 0.5, 0.8]
LEVEL = 0.05 / 6


def shuffled(members, surahs, rng):
    """The openings, moved once, runs of neighbours staying together."""
    having = {s for s, m in zip(surahs, members, strict=True) if m.any()}
    parts = blocks(surahs, having)
    return members[np.concatenate([parts[i] for i in rng.permutation(len(parts))])]


def compute(corpus, parameters) -> Output:
    trials, draws, rng = parameters["trials"], parameters["draws"], corpus.rng
    if not (1 <= trials <= 2000 and 199 <= draws <= 10_000):
        raise ValueError("essais entre 1 et 2 000, tirages entre 199 et 10 000")
    phrases, rhymes, spelled = Phrases(corpus), Rhymes(corpus), Initials(corpus)
    common, known = common_letters(corpus), explanations(corpus)
    openings = np.array([corpus.openings.get(s, "") for s in corpus.surahs])
    places = np.array(corpus.surahs, dtype=float)
    spread = rhymes.values.std(axis=0).mean()

    def order(effect):
        drawn = simulate(places, known["longueur"], rng, 1)[0]
        place = np.argsort(drawn).astype(float)
        for opening in set(openings) - {""}:
            group = openings == opening
            place[group] += effect * (place[group].mean() - place[group])
        # Same places for two surahs: the order between them is drawn.
        place = np.argsort(np.argsort(place + rng.uniform(0, 1e-6, len(place)))) + 1.0
        return max(order_test(place, k, common, rng, draws).p_value for k in known.values())

    def phrase(effect):
        members = shuffled(phrases.members, phrases.surahs, rng)
        close = phrases.close + effect * shared(members[None])[0]
        return max(t.p_value for t in phrases.test(close, members, rng, draws))

    def rhyme(effect):
        members = shuffled(rhymes.members, rhymes.surahs, rng)
        values = rhymes.values + effect * spread * members[:, :, None]
        return rhymes.test(values, members, rng, draws).p_value

    def initial(effect):
        members = shuffled(spelled.members, spelled.surahs, rng)
        return spelled.test(spelled.z + effect * members[:, :, None], members, rng, draws).p_value

    tests = {"ordre du recueil": order, "formules": phrase, "rime": rhyme, "acronymes": initial}
    alarms = {
        name: 100 * np.mean([test(0) <= 0.05 for _ in range(5 * trials)])
        for name, test in tests.items()
    }
    found = np.array(
        [
            [100 * np.mean([test(e) <= LEVEL for _ in range(trials)]) for e in EFFECTS]
            for test in tests.values()
        ]
    )
    return Output(
        measures=[
            Measure("false_alarms_order", alarms["ordre du recueil"], unit="%"),
            Measure("false_alarms_phrases", alarms["formules"], unit="%"),
            Measure("false_alarms_rhyme", alarms["rime"], unit="%"),
            Measure("false_alarms_acronyms", alarms["acronymes"], unit="%"),
            Measure("trials_without_link", 5 * trials),
        ],
        results=[
            Series(
                "detection",
                x=EFFECTS,
                series=dict(zip(tests, found, strict=True)),
                charts=[
                    Line(
                        title="Effets cachés retrouvés",
                        x_label="Effet caché",
                        y_label="Essais où l'effet est retrouvé",
                        unit="%",
                    )
                ],
            ),
            Matrix(
                "detection_map",
                rows=list(tests),
                columns=EFFECTS,
                values=found,
                charts=[
                    Heatmap(
                        title="Effets cachés retrouvés, par test", x_label="Effet caché", unit="%"
                    )
                ],
            ),
        ],
    )
