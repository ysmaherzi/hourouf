"""Example of the `series` format."""

from scipy.stats import mannwhitneyu

from backend.formats import Bars, Lead, Measure, Output, Series

LEAD = Lead(
    title="Frequency of qāf by surah",
    hypothesis="Qāf is more frequent in the surahs that open with it.\n\n"
    "The opening letters themselves are excluded from the count. "
    "*Example lead: it is there to check the tool.*",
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
            Measure("effect", rate[having].mean() - rate[~having].mean(), unit="% points"),
            Measure("p_value", test.pvalue),
        ],
        results=[
            Series(
                "rate",
                x=corpus.surahs,
                series={
                    "opens with qāf": rate.where(having),
                    "other surahs": rate.where(~having),
                },
                charts=[
                    Bars(
                        title="Share of qāf by surah",
                        x_label="Surah",
                        y_label="Share of letters",
                        unit="%",
                        stacked=True,
                    )
                ],
            ),
        ],
    )
