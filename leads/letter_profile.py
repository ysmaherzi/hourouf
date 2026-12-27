"""Example of the `matrix` format."""

from backend.formats import Heatmap, Lead, Matrix, Measure, Output

LEAD = Lead(
    title="Profil des lettres d'ouverture dans les 29 sourates",
    hypothesis="Vue d'ensemble, sans hypothèse testée : la part de chacune des lettres d'ouverture "
    "dans chacune des sourates à lettres, rapportée à sa part moyenne dans les 114 sourates. "
    "1 signifie « comme la moyenne ».\n\n*Piste d'exemple : elle sert à vérifier l'outil.*",
    family="frequency",
    origin="claude",
)


def compute(corpus, parameters) -> Output:
    letters, surahs = corpus.opening_letters, list(corpus.openings)
    ratios = []
    for letter in letters:
        rate = corpus.rate(letter)
        ratios.append((rate[surahs] / rate.mean()).tolist())
    return Output(
        measures=[Measure("max_ratio", max(map(max, ratios)))],
        results=[
            Matrix(
                "ratios",
                rows=letters,
                columns=surahs,
                values=ratios,
                charts=[
                    Heatmap(
                        title="Part de la lettre, rapportée à sa moyenne",
                        x_label="Sourate",
                        y_label="Lettre",
                        midpoint=1,
                    )
                ],
            )
        ],
    )
