"""Example of the `table` format."""

from backend.formats import Lead, Measure, Output, Table, TableView

LEAD = Lead(
    title="Effect of the convention on a count",
    hypothesis="The number of occurrences of a letter in a surah depends on how it is counted. "
    "A count given without its convention cannot be interpreted.\n\n"
    "All conventions are computed, whichever one is chosen at launch. "
    "*Example lead: it is there to check the tool.*",
    family="spelling",
    origin="claude",
    parameters={"letter": "ا", "surah": 2},
)


def compute(corpus, parameters) -> Output:
    letter, surah = parameters["letter"], parameters["surah"]
    rows = []
    for code in corpus.conventions:
        c = corpus.under(code)
        r = c.rules
        rows.append(
            [
                c.text,
                r.hamza,
                "yes" if r.dagger_alif else "no",
                r.ta_marbuta,
                "yes" if r.basmala else "no",
                c.counts(openings=True).at[surah, letter],
            ]
        )
    n = [row[-1] for row in rows]
    return Output(
        measures=[
            Measure("min_count", min(n)),
            Measure("max_count", max(n)),
            Measure("conventions", len(n)),
        ],
        results=[
            Table(
                "counts",
                columns=["Text", "Hamza", "Dagger alif", "Tāʾ marbūṭa", "Basmala", "Count"],
                rows=rows,
                charts=[TableView(title=f"Number of {letter} in surah {surah}")],
            )
        ],
    )
