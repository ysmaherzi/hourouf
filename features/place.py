import pandas as pd

from backend.explore.features import Feature

FEATURE = Feature(
    title="Place",
    rationale="Les lettres pourraient dépendre du rang de la sourate dans le recueil, de son ordre "
    "de révélation ou de sa période.",
    family="structure",
    origin="literature",
    adjust=False,  # these are the controls
)


def compute(corpus):
    info = corpus.info
    return pd.DataFrame(
        {
            "rang dans le recueil": info.index,
            "ordre de révélation": info.revelation_order,
            "période médinoise": info.period == "medinan",
        },
        index=info.index,
    )
