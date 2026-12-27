"""Shared by the features on vocabulary."""

import pandas as pd


def shares(items: pd.Series, surahs: pd.Series, most_common: int) -> pd.DataFrame:
    """Share (%) of the most common items among the words of each surah; missing items count
    as words. No column when nothing is filled in."""
    kept = items.dropna().value_counts().sort_index().sort_values(ascending=False, kind="stable")
    kept = kept.index[:most_common]
    chosen = items.isin(kept)
    counts = pd.crosstab(surahs[chosen], items[chosen]) if len(kept) else pd.DataFrame()
    totals = surahs.value_counts().sort_index()
    return 100 * counts.reindex(index=totals.index, columns=kept, fill_value=0).div(totals, axis=0)
