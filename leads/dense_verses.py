"""Example of the `passages` format."""

from backend.formats import Lead, Measure, Output, Passages, PassagesView

LEAD = Lead(
    title="Verses where a letter is densest",
    hypothesis="Overview, no hypothesis tested: the verses where a letter takes up the largest "
    "share, among those of a minimum length. The words that contain it are highlighted.\n\n"
    "*Example lead: it is there to check the tool.*",
    family="text",
    origin="claude",
    parameters={"letter": "ق", "min_letters": 30, "verses": 10},
)


def compute(corpus, parameters) -> Output:
    letter = parameters["letter"]
    words = corpus.words[~corpus.words.opening].copy()
    counts = words.form.map(corpus.count)
    words["n"] = counts.map(lambda c: c.get(letter, 0))
    words["total"] = counts.map(lambda c: sum(c.values()))
    verses = words.groupby(["surah", "verse"])[["n", "total"]].sum()
    verses = verses[(verses.total >= parameters["min_letters"]) & (verses.n > 0)]
    if verses.empty:
        raise ValueError("no verse meets these conditions")
    verses["share"] = 100 * verses.n / verses.total
    top = verses.sort_values("share", ascending=False, kind="stable").head(parameters["verses"])
    carriers = words[words.n > 0].groupby(["surah", "verse"]).position.agg(list)
    return Output(
        measures=[Measure("max_share", top.share.iloc[0], unit="%")],
        results=[
            Passages(
                "verses",
                passages=[
                    {"text": corpus.text, "surah": s, "verse": v, "words": carriers[s, v]}
                    for s, v in top.index
                ],
                charts=[PassagesView(title=f"Verses where {letter} is densest")],
            )
        ],
    )
