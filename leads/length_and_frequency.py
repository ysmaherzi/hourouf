"""Example of the `points` format."""

from scipy.stats import spearmanr

from backend.formats import Lead, Measure, Output, Points, Scatter

LEAD = Lead(
    title="Part d'une lettre selon la longueur de la sourate",
    hypothesis="La part d'une lettre varie davantage dans les sourates courtes. Il faut en tenir "
    "compte avant de juger une sourate atypique.\n\n"
    "*Piste d'exemple : elle sert à vérifier l'outil.*",
    family="frequency",
    origin="claude",
    parameters={"letter": "ق"},
)


def compute(corpus, parameters) -> Output:
    letter = parameters["letter"]
    rate, totals = corpus.rate(letter), corpus.totals()
    having = corpus.surahs_with(letter)
    deviations = (rate - rate.median()).abs()
    test = spearmanr(totals, deviations)
    return Output(
        measures=[
            Measure("length_deviation_correlation", test.statistic),
            Measure("p_value", test.pvalue),
        ],
        results=[
            Points(
                "surahs",
                points=[
                    {
                        "x": totals[s],
                        "y": rate[s],
                        "label": f"{s}. {corpus.info.name_ar[s]}",
                        "group": f"{letter} en ouverture" if s in having else "autres sourates",
                    }
                    for s in sorted(corpus.surahs, key=lambda s: s not in having)
                ],
                charts=[
                    Scatter(
                        title=f"Part de {letter} et longueur de la sourate",
                        x_label="Nombre de lettres",
                        y_label="Part des lettres (%)",
                    )
                ],
            )
        ],
    )
