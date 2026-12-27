import pandas as pd

from backend.explore.features import Feature

FEATURE = Feature(
    title="Début de verset",
    rationale="Les lettres ouvrent la sourate ; elles pourraient faire écho à la lettre qui ouvre "
    "les versets. On compte la part des versets commençant par chaque lettre courante.",
    family="phonetics",
    origin="claude",
)

INITIALS = "وافقليمكن"  # common first letters, chosen without looking at the surahs


def compute(corpus):
    words = corpus.words[~corpus.words.opening]
    first = words.groupby(["surah", "verse"]).form.first().map(corpus.letters).str[0]
    shares = pd.crosstab(first.index.get_level_values("surah"), first.values, normalize="index")
    return 100 * shares.reindex(columns=list(INITIALS), fill_value=0)
