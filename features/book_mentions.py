import pandas as pd

from backend.corpus.letters import skeleton
from backend.explore.features import Feature

FEATURE = Feature(
    title="Mention du Livre",
    rationale="Observation classique : les lettres d'ouverture sont souvent suivies d'une mention "
    "du Livre (الكتاب) ou du Coran (القرآن). On la cherche dans les trois premiers versets, "
    "puis dans toute la sourate.",
    family="text",
    origin="literature",
)

# Written without vowels; both spellings of each word, uthmani and modern.
BOOK = r"^(?:و|ف|ب|ل|ك)*(?:ال|ل)?(?:كتا?ب|قرءا?ن|قران)(?:ا|ه|ك|نا|هم|كم|ي)?$"


def compute(corpus):
    words = corpus.words[~corpus.words.opening]
    found = words.form.map(skeleton).str.contains(BOOK)
    start = found[words.verse <= 3].groupby(words.surah).any()
    return pd.DataFrame(
        {"trois premiers versets": start, "part des mots": 100 * found.groupby(words.surah).mean()}
    )
