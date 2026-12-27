from backend.explore.features import Feature
from backend.explore.vocabulary import shares

FEATURE = Feature(
    title="Part de la racine",
    rationale="Même idée que pour les mots, sur les 60 racines les plus courantes : une racine "
    "réunit toutes les formes d'un mot. Vide sans le fichier de morphologie.",
    family="text",
    origin="claude",
)


def compute(corpus):
    words = corpus.words[~corpus.words.opening]
    return shares(words.root, words.surah, 60)
