import pandas as pd

from backend.corpus.letters import skeleton
from backend.explore.features import Feature

FEATURE = Feature(
    title="Variété des mots",
    rationale="Les ouvertures pourraient marquer des sourates au vocabulaire à part : plus de "
    "formes différentes, ou plus de formes absentes du reste du texte.",
    family="text",
    origin="claude",
)


def compute(corpus):
    words = corpus.words[~corpus.words.opening]
    forms = words.form.map(skeleton)
    surahs_of_form = words.surah.groupby(forms).transform("nunique")
    by_surah = words.surah
    return pd.DataFrame(
        {
            "formes différentes": 100 * forms.groupby(by_surah).nunique() / by_surah.value_counts(),
            "formes propres à la sourate": 100 * (surahs_of_form == 1).groupby(by_surah).mean(),
        }
    )
