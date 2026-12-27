"""Does the choice of the surahs, or of the letters, form a row of check bits?"""

import numpy as np

from backend.checksum.bits import Bits
from backend.checksum.text import corrected, read
from backend.formats import (
    Distribution,
    Heatmap,
    Histogram,
    Lead,
    Matrix,
    Measure,
    Output,
    Table,
    TableView,
)

LEAD = Lead(
    title="Somme de contrôle : la présence des lettres est-elle un bit de parité ?",
    hypothesis="Le contrôle serait dans le **choix** des sourates ou des lettres, et non dans une "
    "valeur.\n\n"
    "- **114 bits** : une sourate s'ouvre par des lettres, ou non, selon le reste modulo m de ses "
    "lettres, valeurs أبجد, valeurs أبجد × rang, mots ou versets.\n"
    "- **28 bits** : une lettre fait partie des 14, ou non, selon le reste de son nombre "
    "d'occurrences dans tout le Coran, dans les sourates à lettres ou dans les autres.\n"
    "- **Paramètres** : modulos de 2 (parité) à 30, tous les restes, toutes les conventions.\n"
    "- **Hasard** : ouvertures ou lettres déplacées, puis texte remplacé par un texte voisin. On "
    "garde la p la moins favorable.\n\n"
    "Lettres d'ouverture exclues des sommes. Même seuil (2,5 %) que `checksum`. Un vrai bit de "
    "contrôle classerait bien les 114 sourates ou les 28 lettres.",
    family="checksum",
    origin="user",
    status="rejected",
    conclusion="Aucun bit de contrôle (exécutions 32 et 34, 222 720 tests, 60 conventions) : p corrigée 88 % "
    "pour les deux graines. La parité seule classe bien 61 % des sourates et 71 % des lettres au "
    "mieux, sous la convention la plus favorable : p corrigée 100 %.",
    parameters={"draws": 2000, "max_modulus": 30, "every_convention": True},
)
SHOWN = 100


def compute(corpus, parameters) -> Output:
    draws, top = parameters["draws"], parameters["max_modulus"]
    if not 2 <= top <= 100:
        raise ValueError("le modulo maximum doit être compris entre 2 et 100")
    codes = corpus.conventions if parameters["every_convention"] else [corpus.convention]
    texts, readings = read(corpus, codes)
    bits = Bits(texts, readings, corpus.openings, top)
    found = bits.run(corpus.rng, draws)

    def row(c, k, r):
        (kind, name), (m, remainder) = found.kinds[k], found.remainders[r]
        items, marked = {"sourates": 114, "lettres": 28}[kind], found.marked[k]
        size, hits, score = (x[c, k, r] for x in (found.sizes, found.hits, found.scores))
        return [
            kind,
            name,
            m,
            remainder,
            f"{hits} / {marked}",
            size * marked / items,
            100 * (items - marked - size + 2 * hits) / items,
            10**-score,
            corrected(score, found.bests),
            readings[c].code,
            1,
        ]

    rows, seen = [], {}
    for at in np.argsort(-found.scores, axis=None, kind="stable")[: 60 * SHOWN]:
        c, k, r = np.unravel_index(at, found.scores.shape)
        key = (k, r, found.sizes[c, k, r], found.hits[c, k, r])
        if key in seen:
            seen[key][-1] += 1
        elif len(rows) < SHOWN:
            seen[key] = row(c, k, r)
            rows.append(seen[key])

    # Parity alone: the simplest check bit, whatever its score.
    parity = [
        max((row(c, k, r) for c in range(len(readings)) for r in (0, 1)), key=lambda x: x[6])
        for k in range(len(found.kinds))
    ]
    columns = [
        "Bits",
        "Somme",
        "Modulo",
        "Reste",
        "À lettres, avec ce reste",
        "Par hasard",
        "Bien classées (%)",
        "p seule",
        "p corrigée",
        "Convention",
    ]
    moduli = list(range(2, top + 1))
    by_remainder = found.scores.max(axis=0)
    modulus = np.array([m for m, _ in found.remainders])
    best = found.scores.max()
    strictest = max(found.bests, key=lambda b: np.quantile(b, 0.975))
    return Output(
        measures=[
            Measure("p_corrected", corrected(best, found.bests)),
            Measure("p_openings_exchanged", corrected(best, found.bests[:1])),
            Measure("p_text_replaced", corrected(best, found.bests[1:])),
            Measure("tests", bits.size),
            Measure("conventions", len(readings)),
            Measure("best_score", best),
            Measure("score_needed", np.quantile(strictest, 0.975)),
        ],
        results=[
            Table(
                "matches",
                columns=[*columns, "Conventions identiques"],
                rows=rows,
                charts=[TableView(title="Meilleurs bits de contrôle")],
            ),
            Table(
                "parity",
                columns=columns,
                rows=[x[:-1] for x in parity],
                charts=[TableView(title="Parité seule, sous la convention la plus favorable")],
            ),
            Matrix(
                "score_by_modulus",
                rows=[f"{kind} : {name}" for kind, name in found.kinds],
                columns=moduli,
                values=[[row[modulus == m].max() for m in moduli] for row in by_remainder],
                charts=[
                    Heatmap(
                        title="Meilleur score par modulo, toutes conventions et tous restes",
                        x_label="Modulo",
                    )
                ],
            ),
            Distribution(
                "best_by_chance",
                draws=strictest,
                observed=best,
                charts=[
                    Histogram(
                        title="Meilleur score de recherches entières au hasard",
                        x_label="Score (−log₁₀ p)",
                        y_label="Tirages",
                    )
                ],
            ),
        ],
    )
