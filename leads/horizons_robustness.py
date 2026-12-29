"""Do the four low p-values of the "other horizons" survive harder conditions?"""

import numpy as np

from backend.formats import (
    Bars,
    Heatmap,
    Lead,
    Matrix,
    Measure,
    Output,
    Ranking,
    Series,
    Table,
    TableView,
)
from backend.horizons import exchange
from backend.horizons.order import common_letters, explanations, order_test
from backend.horizons.phrases import Phrases
from backend.horizons.ranks import corrected, orders, rank_test
from backend.horizons.rhyme import Rhymes

LEAD = Lead(
    title="Épreuve : les résultats « autres horizons » résistent-ils ?",
    hypothesis="Quatre pistes (`mushaf_order`, `shared_phrases`, `opening_rhyme`, "
    "`opening_order`) sont passées sous leur seuil (exécutions 49 à 53). Cette épreuve a été "
    "écrite **après** avoir vu ces résultats : elle peut les affaiblir, pas les renforcer.\n\n"
    "**Règle fixée avant ce calcul** : un résultat ne tient que si sa p reste sous 0,83 % dans "
    "toutes les conditions suivantes.\n\n"
    "- **Sans un groupe** : on retire tour à tour الم (avec المص et المر), الر, حم (avec عسق), "
    "puis les autres ouvertures. Un fait général ne dépend pas d'un seul groupe.\n"
    "- **Ordre du recueil** : le hasard déplace des suites de six sourates, et regroupe donc aussi "
    "des voisines.\n"
    "- **Formules** : sans les paires à six places ou moins dans le recueil, car deux voisines se "
    "ressemblent déjà.\n"
    "- **Rime** : sans une sourate, tour à tour.\n"
    "- **Ordre interne** : sans une ouverture, tour à tour.\n\n"
    "Retirer des données affaiblit aussi un effet réel : ne pas tenir ne prouve pas l'absence "
    "d'effet, mais interdit de le dire établi.",
    family="structure",
    origin="claude",
    status="proposed",
    conclusion=(
        "**Un seul résultat tient** (exécution 55) : l'ordre du recueil, p 0,02 % dans "
        "toutes les conditions, le minimum possible avec 5 000 tirages. Pire p des "
        "autres : formules 19 %, rime 10 %, ordre interne 8 %."
    ),
    parameters={"draws": 5000},
)
LEVEL = 0.05 / 6
RUN = 6
GROUPS = {
    "sans الم": ("الم", "المص", "المر"),
    "sans الر": ("الر",),
    "sans حم": ("حم", "حمعسق"),
    "sans les autres": ("كهيعص", "طه", "طسم", "طس", "يس", "ص", "ق", "ن"),
}


def compute(corpus, parameters) -> Output:
    draws, rng = parameters["draws"], corpus.rng
    openings = corpus.openings
    phrases, rhymes = Phrases(corpus), Rhymes(corpus)
    known, alphabets = explanations(corpus), orders(corpus)
    places = np.array(corpus.surahs, dtype=float)

    def order(removed=(), run=0):
        kept = {s: o for s, o in openings.items() if o not in removed}
        common = common_letters(corpus, kept)
        return max(order_test(places, k, common, rng, draws, run).p_value for k in known.values())

    def phrase(removed=(), nearest=1):
        members = phrases.members.copy()
        members[[openings.get(s) in removed for s in phrases.surahs]] = 0
        tests = phrases.test(phrases.close, members, rng, draws, nearest)
        return max(t.p_value for t in tests)

    def rhyme(removed=(), surah=None):
        kept = [i for i, s in enumerate(rhymes.surahs) if openings[s] not in removed and s != surah]
        values = rhymes.values[kept]
        return exchange(
            lambda m: np.tensordot(m, values, axes=2).min(axis=1),
            rhymes.members[kept],
            [rhymes.surahs[i] for i in kept],
            rng,
            draws,
        ).p_value

    several = [o for o in dict.fromkeys(openings.values()) if len(o) > 1]

    def ranks(removed=()):
        kept = [o for o in several if o not in removed]
        return corrected(*rank_test(alphabets, kept, rng, draws)).min()

    tests = {
        "ordre du recueil": order,
        "formules": phrase,
        "rime": rhyme,
        "ordre interne": ranks,
    }
    by_group = {
        name: [test(), *(test(removed) for removed in GROUPS.values())]
        for name, test in tests.items()
    }
    by_surah = {s: rhyme(surah=s) for s in rhymes.surahs}
    by_opening = {o: ranks((o,)) for o in several}
    harder = {
        "ordre du recueil": (f"hasard par suites de {RUN} sourates", order(run=RUN)),
        "formules": (f"paires à plus de {RUN} places", phrase(nearest=RUN + 1)),
        "rime": (
            f"sans la sourate {max(by_surah, key=by_surah.get)}",
            max(by_surah.values()),
        ),
        "ordre interne": (
            f"sans {max(by_opening, key=by_opening.get)}",
            max(by_opening.values()),
        ),
    }
    worst = {name: max(*by_group[name][1:], harder[name][1]) for name in tests}
    return Output(
        measures=[
            Measure("worst_p_order", worst["ordre du recueil"]),
            Measure("worst_p_phrases", worst["formules"]),
            Measure("worst_p_rhyme", worst["rime"]),
            Measure("worst_p_ranks", worst["ordre interne"]),
        ],
        results=[
            Matrix(
                "by_group",
                rows=list(tests),
                columns=["tout", *GROUPS],
                values=100 * np.array(list(by_group.values())),
                charts=[Heatmap(title="p-valeur quand on retire un groupe", unit="%")],
            ),
            Table(
                "verdicts",
                columns=["Test", "p de départ", "Condition la plus dure", "p", "Pire p", "Tient"],
                rows=[
                    [
                        name,
                        by_group[name][0],
                        *harder[name],
                        worst[name],
                        "oui" if worst[name] <= LEVEL else "non",
                    ]
                    for name in tests
                ],
                charts=[TableView(title="Résistance de chaque résultat")],
            ),
            Series(
                "rhyme_by_surah",
                x=[f"{s} {openings[s]}" for s in by_surah],
                y=[100 * p for p in by_surah.values()],
                charts=[
                    Bars(title="Rime : p-valeur sans chaque sourate", y_label="p", unit="%"),
                    Ranking(title="Rime : sourates dont dépend le résultat", unit="%"),
                ],
            ),
            Series(
                "ranks_by_opening",
                x=list(by_opening),
                y=[100 * p for p in by_opening.values()],
                charts=[
                    Bars(
                        title="Ordre interne : p-valeur sans chaque ouverture",
                        y_label="p",
                        unit="%",
                    )
                ],
            ),
        ],
    )
