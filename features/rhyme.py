import pandas as pd

from backend.explore.features import Feature

FEATURE = Feature(
    title="Fin de verset",
    rationale="Les lettres pourraient annoncer la rime : on compte la part des versets dont la "
    "dernière lettre écrite est la lettre donnée, et la part de la fin la plus courante.",
    family="phonetics",
    origin="claude",
)

FINALS = "نمارلدبيهت"  # the most common finals, chosen on the whole text


def compute(corpus):
    words = corpus.words[~corpus.words.opening]
    last = words.groupby(["surah", "verse"]).form.last().map(corpus.letters).str[-1]
    shares = pd.crosstab(last.index.get_level_values("surah"), last.values, normalize="index")
    result = 100 * shares.reindex(columns=list(FINALS), fill_value=0)
    result["la plus courante"] = 100 * shares.max(axis=1)
    return result
