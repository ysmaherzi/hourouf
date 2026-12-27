"""Example of the `distribution` format, with parameters and reproducible draws."""

import numpy as np

from backend.formats import Distribution, Histogram, Lead, Measure, Output

LEAD = Lead(
    title="Is an opening letter more frequent in its surahs?",
    hypothesis="We compare the mean share of a letter in the surahs it opens and in the others, "
    "then repeat the measurement while drawing the same number of surahs at random.\n\n"
    "The p-value holds for **a single letter chosen in advance**. Testing several letters "
    "requires a correction. *Example lead: it is there to check the tool.*",
    family="frequency",
    origin="claude",
    parameters={"letter": "ق", "draws": 10000},
)


def compute(corpus, parameters) -> Output:
    letter, draws = parameters["letter"], parameters["draws"]
    if not 1 <= draws <= 1_000_000:
        raise ValueError("draws must be between 1 and 1,000,000")
    rate = corpus.rate(letter).to_numpy()
    having = np.isin(corpus.surahs, corpus.surahs_with(letter))
    k, n = int(having.sum()), len(rate)
    if k == 0:
        raise ValueError(f'"{letter}" does not open any surah')

    def gap(total):
        return total / k - (rate.sum() - total) / (n - k)

    observed = gap(rate[having].sum())
    simulated = np.array(
        [gap(rate[corpus.rng.choice(n, k, replace=False)].sum()) for _ in range(draws)]
    )
    # The +1 counts the observation among the draws: the p-value is never zero.
    p = (1 + (simulated >= observed - 1e-12).sum()) / (draws + 1)
    return Output(
        measures=[
            Measure("effect", observed, unit="% points"),
            Measure("p_value", p),
            Measure("surahs_involved", k),
        ],
        results=[
            Distribution(
                "gaps",
                draws=simulated,
                observed=observed,
                charts=[
                    Histogram(
                        title=f"Gap obtained by chance for {letter}",
                        x_label="Gap in mean share (% points)",
                        y_label="Draws",
                    )
                ],
            )
        ],
    )
