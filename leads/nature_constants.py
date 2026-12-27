"""Numbers drawn from the opening letters against the physical constants."""

import numpy as np

from backend.formats import Distribution, Histogram, Lead, Measure, Output, Table, TableView
from backend.nature.numbers import Comparison, Numbers, smallest_p
from backend.nature.sequences import constants

LEAD = Lead(
    title="Nature : nombres tirés des lettres et constantes physiques",
    hypothesis="Les lettres d'ouverture coderaient des constantes physiques (CODATA 2022).\n\n"
    "- **Nombres** : valeurs أبجد des lettres et des ouvertures, comptages de ces lettres dans "
    "leurs sourates, puis tous les rapports et produits de deux de ces nombres.\n"
    "- **Mêmes chiffres** : comparés à toutes les constantes, sans tenir compte de la "
    "puissance de dix. **Même valeur** : seulement aux constantes sans unité.\n"
    "- **Hasard** : on refait tout avec d'autres lettres tirées parmi les 28, puis en "
    "multipliant toutes les constantes par un même facteur. On garde la p la moins favorable.\n\n"
    "Avec des millions de comparaisons, des coïncidences très précises sont **certaines**. La "
    "question est : y en a-t-il plus, ou de plus précises, qu'avec d'autres lettres ? Les "
    "nombres 14, 29 et 78 sont exclus : ils ne changent pas avec les lettres. Même seuil "
    "(1,7 %) que les deux autres pistes.",
    family="nature",
    origin="user",
    status="rejected",
    conclusion="Aucune liaison (exécution 29, 3,4 millions de comparaisons) : p corrigée 67 %. "
    "D'autres lettres donnent des coïncidences aussi nombreuses et aussi précises. La p très petite "
    "avec les constantes déplacées vient des valeurs rondes de أبجد (1, 10, 100), qui tombent sur "
    "des constantes proches de 1 par convention ; toutes les lettres de valeur ronde le font.",
    parameters={"draws": 10000},
)
SHOWN = 40  # per form


def _name(form: str, position: int, labels: list[str]) -> str:
    if form == "nombre seul":
        return labels[position]
    i, j = np.triu_indices(len(labels), 1)
    k = position % len(i)
    if form == "produit":
        return f"{labels[i[k]]} × {labels[j[k]]}"
    a, b = (i, j) if position < len(i) else (j, i)
    return f"{labels[a[k]]} ÷ {labels[b[k]]}"


def compute(corpus, parameters) -> Output:
    draws, rng = parameters["draws"], corpus.rng
    if not 100 <= draws <= 100_000:
        raise ValueError("le nombre de tirages doit être compris entre 100 et 100 000")
    numbers, comparison = Numbers(corpus), Comparison(constants())
    drawn = numbers.draw()
    labels, logs = list(drawn), np.log(list(drawn.values()))
    gaps = comparison.gaps(logs)
    observed = comparison.statistics(gaps)

    def other_letters():
        moved = numbers.draw(numbers.random_letters(rng))
        return comparison.gaps(np.log(list(moved.values())))

    def other_constants():
        turn = rng.uniform(0, np.log(10))
        return comparison.gaps(logs, shift=rng.uniform(-np.log(2), np.log(2)), turn=turn)

    chances = [
        np.array([comparison.statistics(chance()) for _ in range(draws)])
        for chance in (other_letters, other_constants)
    ]
    (p_a, whole_a), (p_b, whole_b) = (smallest_p(observed, c) for c in chances)
    p = np.maximum(p_a, p_b)

    summary, matches, comparisons = [], [], 0
    sizes = {"nombre seul": len(logs)}
    sizes["rapport"] = len(logs) * (len(logs) - 1)
    sizes["produit"] = sizes["rapport"] // 2
    for k, ((form, mode), (gap, position)) in enumerate(gaps.items()):
        comparisons += sizes[form] * len(gap)
        close = [np.median(-c[:, 2 * k + 1]) for c in chances]
        summary.append(
            [
                form,
                mode,
                sizes[form] * len(gap),
                100 * gap.min(),
                p[2 * k],
                int(-observed[2 * k + 1]),
                max(close),
                p[2 * k + 1],
            ]
        )
        everything = np.arange(len(comparison.all))
        rows = everything if mode == "mêmes chiffres" else comparison.plain
        for at in np.argsort(gap, kind="stable")[:SHOWN]:
            constant = comparison.constants.iloc[rows[at]]
            chance = max(
                (1 + (c[:, 2 * k] <= gap[at] + 1e-15).sum()) / (draws + 1) for c in chances
            )
            matches.append(
                [
                    _name(form, position[at], labels),
                    f"{constant['name']} ({constant.value:.10g} {constant.unit})".replace(
                        " )", ")"
                    ),
                    mode,
                    100 * gap[at],
                    chance,
                ]
            )
    matches.sort(key=lambda m: (m[4], m[3]))
    return Output(
        measures=[
            Measure("p_corrected", max(whole_a, whole_b)),
            Measure("p_letters_moved", whole_a),
            Measure("p_constants_moved", whole_b),
            Measure("tests", comparisons),
            Measure("numbers", len(logs)),
            Measure("constants", len(comparison.all)),
        ],
        results=[
            Table(
                "summary",
                columns=[
                    "Forme",
                    "Comparaison",
                    "Comparaisons faites",
                    "Meilleur écart (%)",
                    "p du meilleur écart",
                    "Constantes approchées",
                    "Par hasard (médiane)",
                    "p du nombre",
                ],
                rows=summary,
                charts=[TableView(title="Les lettres font-elles mieux que le hasard ?")],
            ),
            Table(
                "matches",
                columns=["Lettres", "Constante", "Comparaison", "Écart (%)", "Hasard aussi précis"],
                rows=matches,
                charts=[TableView(title="Coïncidences les plus précises")],
            ),
            Distribution(
                "close_by_chance",
                draws=-chances[0][:, 5],
                observed=-observed[5],
                charts=[
                    Histogram(
                        title="Constantes approchées par un rapport, avec d'autres lettres",
                        x_label="Constantes approchées à 0,001 % près",
                        y_label="Tirages",
                    )
                ],
            ),
        ],
    )
