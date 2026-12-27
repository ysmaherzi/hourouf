"""What is known of the letters, as numbers ready to be set against nature."""

import numpy as np

from backend.corpus.access import Corpus
from backend.corpus.letters import ALPHABET
from backend.explore import all_groups, blocks
from backend.nature.scan import Scan
from backend.nature.sequences import LISTS, mansions, table

ABJAD = "ابجدهوزحطيكلمنسعفصقرشتثخذضظغ"  # eastern order
VALUES = dict(zip(ABJAD, [*range(1, 10), *range(10, 100, 10), *range(100, 1001, 100)], strict=True))
MIN_LETTERS = 1000  # as in the exploration


def abjad(letters: str) -> int:
    return sum(VALUES[x] for x in letters)


def _curve(ranks) -> np.ndarray:
    x = np.asarray(ranks, dtype=float)
    x = (x - x.mean()) / x.std()
    return np.column_stack([x, x**2])


def surah_scan(corpus: Corpus) -> tuple[Scan, list[str], list[str]]:
    """The value of rank n is given to surah n, then to the nth revealed surah."""
    totals, info = corpus.totals(), corpus.info
    surahs = [s for s in corpus.surahs if totals[s] >= MIN_LETTERS]
    openings = [corpus.openings.get(s, "") for s in surahs]
    groups = all_groups(corpus)
    targets = [np.isin(surahs, g.surahs) for g in groups]
    targets += [[len(o) for o in openings], np.log1p([abjad(o) for o in openings])]
    names = [g.label for g in groups] + ["nombre de lettres d'ouverture", "valeur أبجد"]
    runs = blocks(surahs, corpus.openings)

    def move(rng):
        return np.concatenate([runs[i] for i in rng.permutation(len(runs))])

    orders = {"n° de sourate": surahs, "ordre de révélation": info.revelation_order[surahs]}
    base = np.column_stack([np.log(totals[surahs]), info.period[surahs] == "medinan"])
    parts, columns = [], []
    for order, ranks in orders.items():
        data = table(list(ranks))
        # Both orders are controlled for in both cases.
        controls = np.column_stack([base, *(_curve(r) for r in orders.values())])
        parts.append(
            {
                "targets": targets,
                "data": data,
                "controls": controls,
                "ranks": np.asarray(ranks),
                "move": move,
            }
        )
        columns += [f"{c} ({order})" for c in data]
    return Scan(parts), names, columns


def letter_scan(corpus: Corpus) -> tuple[Scan, list[str], list[str]]:
    """The value of rank n is given to the nth of the 28 letters."""
    distinct = set(corpus.openings.values())
    targets = [
        [x in corpus.opening_letters for x in ALPHABET],
        [len(corpus.surahs_with(x)) for x in ALPHABET],
        [sum(x in o for o in distinct) for x in ALPHABET],
    ]
    names = ["lettre d'ouverture ou non", "nombre de sourates ouvertes", "nombre d'ouvertures"]
    parts, columns = [], []
    for order, letters in {"ordre هجائي": ALPHABET, "ordre أبجد": ABJAD}.items():
        ranks = [letters.index(x) + 1 for x in ALPHABET]
        data = table(ranks, LISTS | {"Vingt-huitième du ciel": mansions})
        parts.append(
            {
                "targets": targets,
                "data": data,
                "controls": _curve(ranks),
                "ranks": np.asarray(ranks),
                "move": lambda rng: rng.permutation(len(ALPHABET)),
            }
        )
        columns += [f"{c} ({order})" for c in data]
    return Scan(parts), names, columns
