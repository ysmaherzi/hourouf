import pandas as pd

from backend.explore.features import Feature

FEATURE = Feature(
    title="Rythme des versets",
    rationale="Les sourates à lettres pourraient avoir un rythme plus régulier, ou plus heurté : "
    "dispersion des longueurs de verset, et écart entre versets voisins.",
    family="structure",
    origin="claude",
)


def compute(corpus):
    words = corpus.words[~corpus.words.opening]
    length = words.groupby(["surah", "verse"]).size()
    by_surah = length.groupby("surah")
    mean = by_surah.mean()
    return pd.DataFrame(
        {
            "dispersion des longueurs": by_surah.std() / mean,
            "écart entre versets voisins": by_surah.apply(lambda n: n.diff().abs().mean()) / mean,
        }
    )
