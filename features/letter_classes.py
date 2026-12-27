import pandas as pd

from backend.corpus.letters import ALPHABET
from backend.explore.features import Feature
from backend.explore.vocabulary import CLASSES

FEATURE = Feature(
    title="Classe de lettres",
    rationale="Les lettres d'ouverture pourraient annoncer une couleur sonore de la sourate plutôt "
    "qu'une lettre précise : on compte la part des classes classiques (صفات الحروف), du حلق "
    "et des lettres à points.",
    family="phonetics",
    origin="claude",
    every_convention=True,
)


def compute(corpus):
    counts = corpus.counts()[list(ALPHABET)]
    total = counts.sum(axis=1)
    return pd.DataFrame({n: 100 * counts[list(x)].sum(axis=1) / total for n, x in CLASSES.items()})
