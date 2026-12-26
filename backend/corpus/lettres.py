"""Compter les lettres selon une convention, sans jamais modifier le texte.

Une convention dit à quelle(s) lettre(s) correspond chaque signe écrit :

- `hamza` : `support` compte la lettre qui la porte (أ → ا, ؤ → و, ئ → ي) ;
  `distincte` compte toujours ء ; `alif` compte toujours ا.
- `alif_suscrit` : compter ou non le petit alif (U+0670).
- `ta_marbuta` : ة comptée `ta` (ت) ou `ha` (ه).
- `basmala` : compter ou non la basmala non numérotée placée avant le verset 1.

Choix fixes : ٱ → ا ; ى et ے → ي ; آ → ا, plus la hamza hors convention `support`.
Les voyelles, signes de récitation, petites lettres (ۥ ۦ) et tatweels ne comptent pas.
"""

import re
from collections import Counter
from itertools import product
from typing import Literal

from pydantic import BaseModel, ConfigDict

ALPHABET = "ابتثجحخدذرزسشصضطظعغفقكلمنهوي"
LETTRES = "ء" + ALPHABET
SUPPORTS = {"أ": "ا", "إ": "ا", "ؤ": "و", "ئ": "ي"}
HAMZAS_MARQUES = "\u0654\u0655"  # hamza notée en signe, au-dessus ou en dessous
ALIF_SUSCRIT = "\u0670"
VARIANTES = {"ٱ": "ا", "ى": "ي", "ے": "ي"}

_MOT = re.compile(r"\S+")
_LETTRE = re.compile("[" + LETTRES + "ةآ" + "".join(SUPPORTS) + "".join(VARIANTES) + "]")


class Regles(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    hamza: Literal["support", "distincte", "alif"] = "support"
    alif_suscrit: bool = False
    ta_marbuta: Literal["ta", "ha"] = "ta"
    basmala: bool = False

    def code(self, texte: str) -> str:
        return ".".join(
            [
                texte,
                f"hamza-{self.hamza}",
                "avec-suscrit" if self.alif_suscrit else "sans-suscrit",
                f"marbuta-{self.ta_marbuta}",
                "avec-basmala" if self.basmala else "sans-basmala",
            ]
        )

    def table(self) -> dict[str, str]:
        """Signe écrit → lettre(s) comptée(s). Un signe absent ne compte pas."""
        t = {lettre: lettre for lettre in ALPHABET} | VARIANTES
        t["ة"] = "ت" if self.ta_marbuta == "ta" else "ه"
        if self.alif_suscrit:
            t[ALIF_SUSCRIT] = "ا"
        if self.hamza == "support":
            return t | SUPPORTS | {"ء": "ء", "آ": "ا"}
        hamza = "ء" if self.hamza == "distincte" else "ا"
        return t | dict.fromkeys([*SUPPORTS, "ء", *HAMZAS_MARQUES], hamza) | {"آ": hamza + "ا"}


def toutes_les_regles(avec_basmala: bool = True) -> list[Regles]:
    return [
        Regles(hamza=h, alif_suscrit=a, ta_marbuta=t, basmala=b)
        for h, a, t, b in product(
            ("support", "distincte", "alif"),
            (False, True),
            ("ta", "ha"),
            (False, True) if avec_basmala else (False,),
        )
    ]


def compter(texte: str | Counter, table: dict[str, str]) -> Counter:
    """Compte les lettres d'un texte, ou d'un `Counter` de ses signes."""
    signes = texte if isinstance(texte, Counter) else Counter(texte)
    total: Counter = Counter()
    for signe, n in signes.items():
        for lettre in table.get(signe, ""):
            total[lettre] += n
    return total


def indices(texte: str, lettres: str, table: dict[str, str]) -> list[int]:
    """Positions des signes comptés comme l'une des lettres demandées."""
    voulues = set(lettres)
    return [i for i, signe in enumerate(texte) if voulues & set(table.get(signe, ""))]


def mots(texte: str) -> list[str]:
    """Mots séparés par des espaces ; les signes de pause et numéros isolés sont ignorés."""
    return [m for m in _MOT.findall(texte) if _LETTRE.search(m)]


def squelette(mot: str) -> str:
    """Lettres d'un mot dans la convention par défaut."""
    table = Regles().table()
    return "".join(table.get(signe, "") for signe in mot)
