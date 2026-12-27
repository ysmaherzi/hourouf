"""Example of the `matrix` format."""

from backend.formats import Heatmap, Lead, Matrix, Measure, Output

LEAD = Lead(
    title="Profile of the opening letters in the 29 surahs",
    hypothesis="Overview, no hypothesis tested: the share of each opening letter in each surah "
    "with letters, relative to its mean share across the 114 surahs. "
    '1 means "same as the mean".\n\n*Example lead: it is there to check the tool.*',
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
                        title="Share of the letter, relative to its mean",
                        x_label="Surah",
                        y_label="Letter",
                        midpoint=1,
                    )
                ],
            )
        ],
    )
