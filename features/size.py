import pandas as pd

from backend.explore.features import Feature

FEATURE = Feature(
    title="Taille",
    rationale="Les lettres pourraient signaler les sourates longues, en lettres ou en versets.",
    family="structure",
    origin="claude",
    adjust=False,  # it is one of the controls
)


def compute(corpus):
    return pd.DataFrame(
        {"lettres": corpus.totals(), "versets": corpus.verses.groupby("surah").size()}
    )
