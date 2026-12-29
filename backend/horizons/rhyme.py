"""Rhyme of the verses, compared with the *names* of the opening letters (ميم، نون، صاد...).

A rhyme is what is heard when stopping at the end of a verse: a vowel and a final consonant.
ī and ū rhyme together, as do م and ن: both are the usual licences of the Quranic rhyme.
"""

import re

import numpy as np

from backend.corpus.letters import ALPHABET
from backend.horizons import exchange

FATHA, KASRA, DAMMA, SUKUN = "\u064e", "\u0650", "\u064f", "\u0652"
FATHATAN, DAGGER, SMALL_ZERO = "\u064b", "\u0670", "\u06df"
OPEN = ""
# Ending of the name of each letter that closes an opening: (vowel, final consonant).
NAMES = {
    "م": ("ī/ū", "م"),  # ميم
    "ن": ("ī/ū", "ن"),  # نون
    "س": ("ī/ū", "ن"),  # سين
    "ص": ("ā", "د"),  # صاد
    "ق": ("ā", "ف"),  # قاف
    "ر": ("ā", OPEN),  # را
    "ه": ("ā", OPEN),  # ها
}
CLOSERS = list(NAMES)
FIRST_VERSES = 10

_UNIT = re.compile(r"([ء-غف-يٱـ])([^ء-غف-يٱـ]*)")


def ending(word: str) -> tuple[str, str]:
    """Vowel and final consonant heard when stopping on this word."""
    units = [list(u) for u in _UNIT.findall(word)]
    if len(units) > 1 and units[-1][0] == "ا" and SMALL_ZERO in units[-1][1]:
        units.pop()  # silent alif after و
    # A tatweel only carries the sign written above it.
    for i in range(len(units) - 1, 0, -1):
        if units[i][0] == "ـ":
            units[i - 1][1] += units.pop(i)[1]
    letter, signs = units[-1]
    before, before_signs = units[-2] if len(units) > 1 else ("", "")
    if FATHATAN in signs and letter != "ة":
        return "ā", OPEN
    if letter in "اآ":
        return "ā", OPEN
    if letter == "ى" and (DAGGER in signs or FATHA in before_signs or FATHATAN in before_signs):
        return "ā", OPEN
    if letter in "يى" and KASRA in before_signs and "\u0651" not in signs:
        return "ī/ū", OPEN
    if letter == "و" and DAMMA in before_signs and "\u0651" not in signs:
        return "ī/ū", OPEN
    if letter in "هة" and DAGGER in signs:
        return "ā", OPEN
    final = {"ة": "ه", "ى": "ي", "أ": "ء", "إ": "ء", "ؤ": "ء", "ئ": "ء"}.get(letter, letter)
    vowel = "brève"
    still = not set(before_signs) & {FATHA, KASRA, DAMMA}
    earlier = units[-3][1] if len(units) > 2 else ""
    if before in ("ا", "آ") or DAGGER in before_signs:
        vowel = "ā"
    elif before in ("ي", "ى") and still:
        vowel = "ī/ū" if KASRA in earlier else "ay/aw"
    elif before == "و" and still:
        vowel = "ī/ū" if DAMMA in earlier else "ay/aw"
    elif before == "ـ":
        vowel = "brève"
    return vowel, final


def match(a: tuple[str, str], b: tuple[str, str]) -> float:
    """Half a point for the vowel, half for the final consonant."""

    def group(consonant):
        return "nasal" if consonant in ("م", "ن") else consonant

    return 0.5 * (a[0] == b[0]) + 0.5 * (group(a[1]) == group(b[1]))


def verse_endings(corpus) -> dict[int, list[tuple[str, str]]]:
    """Surahs with openings → ending of each verse, except those made of letters only."""
    words = corpus.words[~corpus.words.opening & corpus.words.surah.isin(list(corpus.openings))]
    last = words.groupby(["surah", "verse"]).form.last()
    return {s: [ending(w) for w in forms] for s, forms in last.groupby(level="surah")}


class Rhymes:
    def __init__(self, corpus):
        self.surahs = list(corpus.openings)
        self.endings = verse_endings(corpus)
        # Surahs × closing letters × (first verses, whole surah): mean match.
        self.values = np.array(
            [
                [
                    [np.mean([match(e, NAMES[x]) for e in part]) for part in (found[:10], found)]
                    for x in CLOSERS
                ]
                for found in (self.endings[s] for s in self.surahs)
            ]
        )
        self.members = np.array(
            [[corpus.openings[s][-1] == x for x in CLOSERS] for s in self.surahs], dtype=float
        )

    def test(self, values, members, rng, draws):
        def statistic(m):
            return (np.tensordot(m, values, axes=2) / len(self.surahs)).min(axis=1)

        return exchange(statistic, members, self.surahs, rng, draws)


assert set(CLOSERS) <= set(ALPHABET)
