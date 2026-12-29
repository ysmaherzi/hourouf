"""Written shapes of the letters without their dots. Exact probabilities, no draws."""

from math import comb

import numpy as np

from backend.explore.vocabulary import CLASSES

DOTTED = set(CLASSES["المنقوطة"])
# Letters that share one shape once the dots are removed.
SHAPES = {
    "lettre isolée": ["ا", "بتث", "جحخ", "دذ", "رز", "سش", "صض", "طظ", "عغ", "ف", "ق", "ك"]
    + ["ل", "م", "ن", "ه", "و", "ي"],
    "milieu de mot": ["ا", "بتثني", "جحخ", "دذ", "رز", "سش", "صض", "طظ", "عغ", "فق", "ك"]
    + ["ل", "م", "ه", "و"],
}


def distinct_shapes(shapes: list[str], size: int) -> np.ndarray:
    """Probability of covering 0, 1, 2… shapes with `size` letters drawn at random."""
    ways = np.zeros((len(shapes) + 1, size + 1))  # shapes covered × letters drawn
    ways[0, 0] = 1
    for shape in shapes:
        following = ways.copy()
        for taken in range(1, min(len(shape), size) + 1):
            following[1:, taken:] += comb(len(shape), taken) * ways[:-1, : size + 1 - taken]
        ways = following
    return ways[:, size] / comb(sum(map(len, shapes)), size)


def undotted_choices(shapes: list[str]) -> np.ndarray:
    """Probability of 0, 1, 2… undotted letters when one letter is drawn from each shape."""
    law = np.ones(1)
    for shape in shapes:
        p = sum(x not in DOTTED for x in shape) / len(shape)
        law = np.convolve(law, [1 - p, p])
    return law
