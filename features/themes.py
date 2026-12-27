import pandas as pd

from backend.corpus.letters import skeleton
from backend.explore.features import Feature

FEATURE = Feature(
    title="Thème",
    rationale="Les sourates à lettres parlent souvent de révélation et de récits de prophètes. "
    "On compte des familles de mots fixées d'avance : la descente du texte, les signes, "
    "les prophètes nommés, le Seigneur, la parole rapportée.",
    family="text",
    origin="claude",
)

START = r"^(?:و|ف|ب|ل|ك|ا)*"
WORDS = {
    "descente (نزل)": START + r"(?:ال|[ينت])?ت?نزي?ل",
    "signes (ءايات)": r"^(?:و|ف|ب|ل|ك|ا)*(?:ءا?يا?ت|(?<=ب)ايا?ت)",
    "prophètes": r"^(?:و|ف|ب|ل|ك)*(?:موسي|ابره[ي]?م|نوح|عيسي|يوسف|لوط|هود|شعيب|هرون|هارون|داود|"
    r"سليمن|سليمان|يعقوب|اسحق|اسماعيل|اسمعيل|زكريا|يحيي|ايوب|يونس|ءادم|ادم)ا?$",
    "Seigneur (رب)": r"^(?:و|ف|ب|ل|ك)*رب(?:ك|ه|ي|نا|كم|هم|ها|كما|هما)?$",
    "parole (قال)": r"^(?:و|ف)*(?:قال|قالوا|قالت|قل|يقول|يقولون|قيل)$",
}


def compute(corpus):
    words = corpus.words[~corpus.words.opening]
    forms = words.form.map(skeleton)
    return pd.DataFrame(
        {
            name: 100 * forms.str.contains(pattern).groupby(words.surah).mean()
            for name, pattern in WORDS.items()
        }
    )
