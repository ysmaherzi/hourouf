"""Count letters under a convention, without ever changing the text.

A convention says which letter(s) each written sign stands for:

- `hamza`: `seat` counts the letter that carries it (أ → ا, ؤ → و, ئ → ي);
  `separate` always counts ء; `alif` always counts ا.
- `dagger_alif`: whether to count the small superscript alif (U+0670).
- `ta_marbuta`: ة counted as `ta` (ت) or `ha` (ه).
- `basmala`: whether to count the unnumbered basmala placed before verse 1.

Fixed choices: ٱ → ا; ى and ے → ي; آ → ا, plus the hamza unless the rule is `seat`.
Vowels, recitation signs, small letters (ۥ ۦ) and tatweels do not count.
"""

import re
from collections import Counter
from itertools import product
from typing import Literal

from pydantic import BaseModel, ConfigDict

ALPHABET = "ابتثجحخدذرزسشصضطظعغفقكلمنهوي"
LETTERS = "ء" + ALPHABET
SEATS = {"أ": "ا", "إ": "ا", "ؤ": "و", "ئ": "ي"}
HAMZA_MARKS = "\u0654\u0655"  # hamza written as a mark, above or below
DAGGER_ALIF = "\u0670"
VARIANTS = {"ٱ": "ا", "ى": "ي", "ے": "ي"}

_WORD = re.compile(r"\S+")
_LETTER = re.compile("[" + LETTERS + "ةآ" + "".join(SEATS) + "".join(VARIANTS) + "]")


class Rules(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    hamza: Literal["seat", "separate", "alif"] = "seat"
    dagger_alif: bool = False
    ta_marbuta: Literal["ta", "ha"] = "ta"
    basmala: bool = False

    def code(self, text: str) -> str:
        return ".".join(
            [
                text,
                f"hamza-{self.hamza}",
                "with-dagger" if self.dagger_alif else "no-dagger",
                f"marbuta-{self.ta_marbuta}",
                "with-basmala" if self.basmala else "no-basmala",
            ]
        )

    def table(self) -> dict[str, str]:
        """Written sign → counted letter(s). A missing sign does not count."""
        t = {letter: letter for letter in ALPHABET} | VARIANTS
        t["ة"] = "ت" if self.ta_marbuta == "ta" else "ه"
        if self.dagger_alif:
            t[DAGGER_ALIF] = "ا"
        if self.hamza == "seat":
            return t | SEATS | {"ء": "ء", "آ": "ا"}
        hamza = "ء" if self.hamza == "separate" else "ا"
        return t | dict.fromkeys([*SEATS, "ء", *HAMZA_MARKS], hamza) | {"آ": hamza + "ا"}


def all_rules(with_basmala: bool = True) -> list[Rules]:
    return [
        Rules(hamza=h, dagger_alif=a, ta_marbuta=t, basmala=b)
        for h, a, t, b in product(
            ("seat", "separate", "alif"),
            (False, True),
            ("ta", "ha"),
            (False, True) if with_basmala else (False,),
        )
    ]


def count(text: str | Counter, table: dict[str, str]) -> Counter:
    """Counts the letters of a text, or of a `Counter` of its signs."""
    signs = text if isinstance(text, Counter) else Counter(text)
    total: Counter = Counter()
    for sign, n in signs.items():
        for letter in table.get(sign, ""):
            total[letter] += n
    return total


def indices(text: str, letters: str, table: dict[str, str]) -> list[int]:
    """Positions of the signs counted as one of the requested letters."""
    wanted = set(letters)
    return [i for i, sign in enumerate(text) if wanted & set(table.get(sign, ""))]


def words(text: str) -> list[str]:
    """Space-separated words; standalone pause marks and numbers are ignored."""
    return [w for w in _WORD.findall(text) if _LETTER.search(w)]


def skeleton(word: str) -> str:
    """Letters of a word under the default convention."""
    table = Rules().table()
    return "".join(table.get(sign, "") for sign in word)
