import pandas as pd

from backend.explore.features import Feature

FEATURE = Feature(
    title="Forme des versets",
    rationale="Les sourates à lettres pourraient avoir un rythme propre : versets ou mots plus longs.",
    family="structure",
    origin="claude",
)


def compute(corpus):
    words = corpus.words[~corpus.words.opening]
    n_words = words.groupby("surah").size()
    n_verses = corpus.verses.groupby("surah").size()
    return pd.DataFrame(
        {"mots par verset": n_words / n_verses, "lettres par mot": corpus.totals() / n_words}
    )
