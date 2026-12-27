"""Example of the `series` format."""

from scipy.stats import mannwhitneyu

from backend.formats import Bars, Lead, Measure, Output, Series

LEAD = Lead(
    title="Fréquence du ق par sourate",
    hypothesis="Le ق est plus fréquent dans les sourates qui l'ont en ouverture.\n\n"
    "Les lettres d'ouverture elles-mêmes sont exclues du comptage. "
    "*Piste d'exemple : elle sert à vérifier l'outil.*",
    family="frequency",
    origin="literature",
)


def compute(corpus, parameters) -> Output:
    rate = corpus.rate("ق")
    having = rate.index.isin(corpus.surahs_with("ق"))
    test = mannwhitneyu(rate[having], rate[~having], alternative="greater")
    return Output(
        measures=[
            Measure("rate_surah_50", rate[50], unit="%"),
            Measure("effect", rate[having].mean() - rate[~having].mean(), unit="points de %"),
            Measure("p_value", test.pvalue),
        ],
        results=[
            Series(
                "rate",
                x=corpus.surahs,
                series={
                    "ق en ouverture": rate.where(having),
                    "autres sourates": rate.where(~having),
                },
                charts=[
                    Bars(
                        title="Part du ق par sourate",
                        x_label="Sourate",
                        y_label="Part des lettres",
                        unit="%",
                        stacked=True,
                    )
                ],
            ),
        ],
    )
