from backend.corpus.letters import ALPHABET
from backend.explore.features import Feature

FEATURE = Feature(
    title="Part de la lettre",
    rationale="Une lettre d'ouverture pourrait annoncer une lettre plus fréquente, ou plus rare, "
    "dans la sourate. Les lettres d'ouverture elles-mêmes sont exclues du comptage.",
    family="frequency",
    origin="literature",
    every_convention=True,
)


def compute(corpus):
    counts = corpus.counts()
    return 100 * counts[list(ALPHABET)].div(counts.sum(axis=1), axis=0)
