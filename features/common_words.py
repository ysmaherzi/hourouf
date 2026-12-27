from backend.corpus.letters import skeleton
from backend.explore.features import Feature
from backend.explore.vocabulary import shares

FEATURE = Feature(
    title="Part du mot",
    rationale="Les sourates à lettres pourraient partager un vocabulaire. On prend les 40 formes "
    "écrites les plus courantes de tout le texte, sans choisir selon les sourates.",
    family="text",
    origin="claude",
)


def compute(corpus):
    words = corpus.words[~corpus.words.opening]
    return shares(words.form.map(skeleton), words.surah, 40)
