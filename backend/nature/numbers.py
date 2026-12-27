"""Numbers drawn from the opening letters, compared with the physical constants.

A number matches a constant in two ways: by its digits, whatever the power of ten, for every
constant (the unit is arbitrary); or by its value, for constants without a unit.
"""

import numpy as np
import pandas as pd

from backend.corpus.access import Corpus
from backend.corpus.letters import ALPHABET
from backend.nature.letters import VALUES

FORMS = {"nombre seul": 1e-3, "rapport": 1e-5, "produit": 1e-5}  # gap counted as close
MODES = ("mêmes chiffres", "même valeur")
LOG10 = np.log(10)


class Numbers:
    def __init__(self, corpus: Corpus):
        self.counts = corpus.counts()[list(ALPHABET)]
        self.table = self.counts.to_numpy()
        self.rows = {s: i for i, s in enumerate(self.counts.index)}
        self.openings = corpus.openings
        self.used = corpus.opening_letters

    def draw(self, moved: dict[str, str] | None = None) -> dict[str, float]:
        """Label → number. `moved` replaces the opening letters by others, to imitate chance."""
        moved = moved or {x: x for x in ALPHABET}
        column = {x: ALPHABET.index(moved[x]) for x in ALPHABET}
        value = {x: VALUES[moved[x]] for x in ALPHABET}
        found = {f"أبجد {x}": value[x] for x in self.used}
        distinct = dict.fromkeys(self.openings.values())
        sums = {o: sum(value[x] for x in o) for o in distinct}
        found |= {f"أبجد {o}": n for o, n in sums.items() if len(o) > 1}
        found["أبجد des 14 lettres"] = sum(value[x] for x in self.used)
        found["أبجد des ouvertures distinctes"] = sum(sums.values())
        found["أبجد des 29 ouvertures"] = sum(sums[o] for o in self.openings.values())
        by_surah = {
            s: self.table[self.rows[s], [column[x] for x in o]].sum()
            for s, o in self.openings.items()
        }
        found |= {
            f"lettres de {o} dans la sourate {s}": by_surah[s] for s, o in self.openings.items()
        }
        for x in self.used:
            where = [self.rows[s] for s, o in self.openings.items() if x in o]
            found[f"{x} dans les sourates qu'il ouvre"] = self.table[where, column[x]].sum()
        found["lettres d'ouverture dans leurs sourates"] = sum(by_surah.values())
        return {k: float(v) for k, v in found.items() if v > 0}

    def random_letters(self, rng: np.random.Generator) -> dict[str, str]:
        return dict(zip(ALPHABET, rng.permutation(list(ALPHABET)), strict=True))


def forms(logs: np.ndarray) -> dict[str, np.ndarray]:
    """Logarithms of the numbers alone, of their ratios and of their products."""
    i, j = np.triu_indices(len(logs), 1)
    ratio = logs[i] - logs[j]
    return {
        "nombre seul": logs,
        "rapport": np.concatenate([ratio, -ratio]),
        "produit": logs[i] + logs[j],
    }


def nearest(values: np.ndarray, targets: np.ndarray, period: float | None = None):
    """Distance from each target to the nearest value, and the position of that value."""
    if period:
        values, targets = values % period, targets % period
    order = np.argsort(values)
    v = values[order]
    if period:
        v = np.concatenate([[v[-1] - period], v, [v[0] + period]])
        order = np.concatenate([[order[-1]], order, [order[0]]])
    right = np.clip(np.searchsorted(v, targets), 1, len(v) - 1)
    left = right - 1
    chosen = np.where(targets - v[left] <= v[right] - targets, left, right)
    return np.abs(v[chosen] - targets), order[chosen]


class Comparison:
    def __init__(self, constants: pd.DataFrame):
        self.constants = constants
        self.all = np.log(constants.value.to_numpy())
        self.plain = np.flatnonzero(constants.unit == "")

    def gaps(self, logs: np.ndarray, shift: float = 0.0, turn: float = 0.0) -> dict:
        """(form, mode) → gaps and positions. Shift and turn move all constants together."""
        result = {}
        for form, values in forms(logs).items():
            result[form, MODES[0]] = nearest(values, self.all + turn, LOG10)
            result[form, MODES[1]] = nearest(values, self.all[self.plain] + shift)
        return result

    def statistics(self, gaps: dict) -> np.ndarray:
        """Small is remarkable: best gap, and minus the number of close matches."""
        out = []
        for (form, _), (gap, _) in gaps.items():
            out += [gap.min(), -(gap <= FORMS[form]).sum()]
        return np.array(out)


def smallest_p(observed: np.ndarray, simulated: np.ndarray) -> tuple[np.ndarray, float]:
    """p-value of each statistic, then of the smallest of them after the whole search."""
    draws = len(simulated)
    p = (1 + (simulated <= observed + 1e-15).sum(axis=0)) / (draws + 1)
    ordered = np.sort(simulated, axis=0)
    each = np.column_stack(
        [
            np.searchsorted(ordered[:, k], simulated[:, k] + 1e-15, side="right") / draws
            for k in range(simulated.shape[1])
        ]
    ).min(axis=1)
    return p, (1 + (each <= p.min() + 1e-12).sum()) / (draws + 1)
