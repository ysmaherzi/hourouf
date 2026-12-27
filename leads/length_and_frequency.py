"""Example of the `points` format."""

from scipy.stats import spearmanr

from backend.formats import Lead, Measure, Output, Points, Scatter

LEAD = Lead(
    title="Share of a letter by surah length",
    hypothesis="The share of a letter varies more in short surahs. This must be taken into "
    "account before calling a surah atypical.\n\n"
    "*Example lead: it is there to check the tool.*",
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
                        "label": f"{s}. {corpus.info.name_en[s]}",
                        "group": f"opens with {letter}" if s in having else "other surahs",
                    }
                    for s in sorted(corpus.surahs, key=lambda s: s not in having)
                ],
                charts=[
                    Scatter(
                        title=f"Share of {letter} and surah length",
                        x_label="Number of letters",
                        y_label="Share of letters (%)",
                    )
                ],
            )
        ],
    )
