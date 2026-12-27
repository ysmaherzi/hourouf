import pandas as pd

from backend.corpus.letters import skeleton
from backend.explore.features import Feature

FEATURE = Feature(
    title="Écho de lettres",
    rationale="Des lettres énoncées une à une pourraient annoncer un jeu sur les sons : lettre "
    "répétée dans un même mot, ou mot commençant par la même lettre que le précédent.",
    family="phonetics",
    origin="claude",
)


def compute(corpus):
    words = corpus.words[~corpus.words.opening]
    forms = words.form.map(skeleton)
    repeated = forms.map(lambda f: len(set(f)) < len(f))
    first = forms.str[0]
    same = first == first.groupby([words.surah, words.verse]).shift()
    return pd.DataFrame(
        {
            "lettre répétée dans le mot": 100 * repeated.groupby(words.surah).mean(),
            "même initiale que le mot précédent": 100 * same.groupby(words.surah).mean(),
        }
    )
