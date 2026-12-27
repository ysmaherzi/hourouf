"""Tests every target (what is known of the letters) against every list found in nature.

The score is a partial correlation × √degrees of freedom, on normal scores, as in
backend/explore. Rank and its square are always controlled for: the openings are mostly
early surahs, and anything that grows with rank (atomic mass...) would look linked.

Lists found in nature are smooth, so moving the openings may not be enough to imitate
chance. Two kinds of chance are simulated, and the least favourable p-value is kept:
- the letters move, the lists stay;
- the letters stay, each list becomes a random one with the same smoothness.
"""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from backend.explore import normal_scores

BATCH = 100


def surrogates(rng: np.random.Generator, data: np.ndarray, basis: np.ndarray) -> np.ndarray:
    """Random columns with the same spectrum, hence the same smoothness, as the residuals."""
    residual = data - basis @ (basis.T @ data)
    spectrum = np.fft.rfft(residual, axis=0)
    phases = np.exp(2j * np.pi * rng.random(spectrum.shape))
    phases[0] = 1
    if len(data) % 2 == 0:
        phases[-1] = np.sign(phases[-1].real)
    return np.fft.irfft(spectrum * phases, n=len(data), axis=0)


@dataclass
class Found:
    scores: np.ndarray  # targets × properties
    p_values: np.ndarray  # each test alone, least favourable chance
    p_corrected: np.ndarray  # after the whole scan, least favourable chance
    p_by_chance: tuple[np.ndarray, np.ndarray]  # corrected, for each kind of chance
    best_by_chance: np.ndarray  # best scores under the strictest kind of chance


class Scan:
    def __init__(self, blocks: list[dict]):
        """Blocks: targets (t × n), data (n × p), controls (n × c), ranks (n), move(rng) → n
        positions. Smoothness is that of the list, read in the order of the ranks.
        All blocks share the same targets and move together: they differ by the ranks used."""
        self.move: Callable = blocks[0]["move"]
        self.targets = np.asarray(blocks[0]["targets"], dtype=float)
        self.bases = [
            np.linalg.qr(np.column_stack([np.ones(len(b["data"])), b["controls"]]))[0]
            for b in blocks
        ]
        self.orders = [np.argsort(b["ranks"]) for b in blocks]
        self.data = [normal_scores(np.asarray(b["data"], dtype=float)) for b in blocks]

    def ready(self, data: list[np.ndarray]) -> list[np.ndarray]:
        result = []
        for y, basis in zip(data, self.bases, strict=True):
            y = y - basis @ (basis.T @ y)
            size = np.sqrt((y**2).sum(axis=0))
            size[size < 1e-9] = np.inf
            result.append(y / size * np.sqrt(len(y) - basis.shape[1] - 1))
        return result

    def score(self, targets: np.ndarray, ready: list[np.ndarray]) -> np.ndarray:
        """Targets: … × t × n. Gives … × t × all properties."""
        parts = []
        for y, basis in zip(ready, self.bases, strict=True):
            left = (targets**2).sum(-1) - ((targets @ basis) ** 2).sum(-1)
            parts.append(targets @ y / np.sqrt(np.maximum(left, 1e-9))[..., None])
        return np.concatenate(parts, axis=-1)

    def _moved(self, rng, draws, ready):
        for start in range(0, draws, BATCH):
            moves = np.array([self.move(rng) for _ in range(min(BATCH, draws - start))])
            yield self.score(self.targets[:, moves].transpose(1, 0, 2), ready)

    def _smooth(self, rng, draws):
        for _ in range(draws):
            yield self.score(self.targets, self.ready(self.random_lists(rng)))[None]

    def random_lists(self, rng: np.random.Generator) -> list[np.ndarray]:
        result = []
        for y, basis, order in zip(self.data, self.bases, self.orders, strict=True):
            random = np.empty_like(y)
            random[order] = surrogates(rng, y[order], basis[order])
            result.append(random)
        return result

    def run(self, rng: np.random.Generator, draws: int, data: list | None = None) -> Found:
        if not 100 <= draws <= 100_000:
            raise ValueError("le nombre de tirages doit être compris entre 100 et 100 000")
        ready = self.ready(self.data if data is None else data)
        scores = self.score(self.targets, ready)
        size = np.abs(scores) - 1e-9
        alone, corrected, bests = [], [], []
        for simulated in (self._moved(rng, draws, ready), self._smooth(rng, draws)):
            reached, best = np.ones(size.shape), []
            for z in simulated:
                z = np.abs(z)
                reached += (z >= size).sum(axis=0)
                best.append(z.max(axis=(1, 2)))
            best = np.sort(np.concatenate(best))
            alone.append(reached / (draws + 1))
            corrected.append((1 + draws - np.searchsorted(best, size)) / (draws + 1))
            bests.append(best)
        strictest = max(bests, key=lambda b: np.quantile(b, 0.95))
        return Found(
            scores, np.maximum(*alone), np.maximum(*corrected), tuple(corrected), strictest
        )
