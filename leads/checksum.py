"""Do the openings hold the value of a checksum of the text?"""

import numpy as np

from backend.checksum.search import COLUMNS, SCOPES, SUMS, VALUES, Search, needed
from backend.checksum.text import corrected, read
from backend.formats import (
    Distribution,
    Histogram,
    Lead,
    Line,
    Measure,
    Output,
    Series,
    Table,
    TableView,
)

LEAD = Lead(
    title="Somme de contrôle : les ouvertures vérifient-elles le texte ?",
    hypothesis="Chaque ouverture donnerait la somme de contrôle du texte : une somme sur le texte, "
    "modulo m, retomberait sur une valeur tirée des lettres. Une seule lettre ajoutée ou perdue "
    "se verrait.\n\n"
    "- **Texte contrôlé** : la sourate, le texte jusqu'à l'ouverture suivante, tout le reste du "
    "Coran, les sourates de même ouverture, les sourates ayant la lettre.\n"
    "- **Somme** : lettres de l'ouverture, toutes les lettres, valeurs أبجد, valeurs أبجد × rang "
    "(sensible à l'ordre, comme un ISBN), mots, versets ; lettres d'ouverture exclues, puis "
    "incluses pour les quatre premières.\n"
    "- **Valeur attendue** : 0 (divisibilité, dont le 19 souvent cité), nombre de lettres, valeur "
    "أبجد, rangs dans les deux ordres ; somme égale à cette valeur, ou ramenée à 0 par elle.\n"
    "- **Paramètres** : tous les modulos de 2 à 128 et toutes les conventions. La meilleure "
    "convention est gardée, car une somme de contrôle n'est juste que sous une seule façon de "
    "compter ; la correction en tient compte.\n"
    "- **Hasard** : ouvertures échangées entre elles, puis texte remplacé par un texte voisin de "
    "même composition. On garde la p la moins favorable.\n\n"
    "**Seuil : 2,5 %**, car deux pistes cherchent (celle-ci et `checksum_bits`). Une vraie somme de "
    "contrôle marcherait pour les 29 ouvertures, pas pour quelques-unes.",
    family="checksum",
    origin="user",
    status="rejected",
    conclusion="Aucune somme de contrôle (exécutions 31 et 33, 2,9 millions de tests, 60 conventions) : "
    "p corrigée 18 % et 25 % selon la graine. La meilleure relation n'est juste que pour 5 ouvertures "
    "sur 14, sous une seule convention ; une vraie somme de contrôle le serait pour toutes. Modulo 19 "
    "pris seul : 7 ouvertures sur 29 au mieux, p 89 % et 84 %. Seules les formules listées sont "
    "écartées, pas toute somme de contrôle imaginable.",
    parameters={"draws": 2000, "max_modulus": 128, "every_convention": True},
)
SHOWN = 100


def compute(corpus, parameters) -> Output:
    draws, top = parameters["draws"], parameters["max_modulus"]
    if not 19 <= top <= 1000:
        raise ValueError("le modulo maximum doit être compris entre 19 et 1 000")
    codes = corpus.conventions if parameters["every_convention"] else [corpus.convention]
    texts, readings = read(corpus, codes)
    search = Search(texts, readings, corpus.openings, top)
    found = search.run(corpus.rng, draws)
    moduli = search.moduli

    rows, seen = [], {}
    for at in np.argsort(-found.scores, axis=None, kind="stable")[: 60 * SHOWN]:
        c, t, m = np.unravel_index(at, found.scores.shape)
        test, hits = search.tests[t], int(found.hits[c, t, m])
        key = (t, m, hits)
        if key in seen:  # the same result under another convention
            seen[key][-1] += 1
            continue
        if len(rows) == SHOWN:
            continue
        name, included = COLUMNS[test.column]
        score = found.scores[c, t, m]
        seen[key] = [
            SCOPES[test.scope.name],
            SUMS[name] + (" (ouverture incluse)" if included else ""),
            ("= " if test.relation == 1 else "+ ") + VALUES[test.value],
            int(moduli[m]),
            f"{hits} / {test.scope.n}",
            test.scope.n * found.expected[c, t, m],
            10**-score,
            corrected(score, found.bests),
            readings[c].code,
            1,
        ]
        rows.append(seen[key])

    best = found.scores.max()
    strictest = max(found.bests, key=lambda b: np.quantile(b, 0.975))
    whole = np.array([t.scope.n == len(corpus.openings) for t in search.tests])
    reached = found.hits[:, whole].max(axis=(0, 1))
    threshold = np.quantile(strictest, 0.975)
    by_modulus = found.scores.max(axis=(0, 1))
    nineteen = int(np.flatnonzero(moduli == 19)[0])
    return Output(
        measures=[
            Measure("p_corrected", corrected(best, found.bests)),
            Measure("p_openings_exchanged", corrected(best, found.bests[:1])),
            Measure("p_text_replaced", corrected(best, found.bests[1:])),
            Measure(
                "p_modulus_19",
                corrected(
                    by_modulus[nineteen],
                    [found.exchanged[:, nineteen], found.neighbours[:, nineteen]],
                ),
            ),
            Measure("tests", search.size),
            Measure("conventions", len(readings)),
            Measure("best_score", best),
            Measure("score_needed", threshold),
        ],
        results=[
            Table(
                "matches",
                columns=[
                    "Texte contrôlé",
                    "Somme",
                    "Valeur attendue",
                    "Modulo",
                    "Ouvertures justes",
                    "Par hasard",
                    "p seule",
                    "p corrigée",
                    "Convention",
                    "Conventions identiques",
                ],
                rows=rows,
                charts=[TableView(title="Meilleures sommes de contrôle")],
            ),
            Series(
                "openings_needed",
                x=moduli,
                series={
                    "meilleur résultat obtenu": reached,
                    "nécessaire pour être significatif": needed(
                        threshold, len(corpus.openings), moduli
                    ),
                    "somme de contrôle parfaite": np.full(len(moduli), len(corpus.openings)),
                },
                charts=[
                    Line(
                        title="Ouvertures justes, sur 29",
                        x_label="Modulo",
                        y_label="Ouvertures justes",
                    )
                ],
            ),
            Series(
                "score_by_modulus",
                x=moduli,
                series={
                    "obtenu": by_modulus,
                    "hasard (médiane)": np.maximum(
                        np.median(found.exchanged, axis=0), np.median(found.neighbours, axis=0)
                    ),
                    "hasard (1 fois sur 20)": np.maximum(
                        np.quantile(found.exchanged, 0.95, axis=0),
                        np.quantile(found.neighbours, 0.95, axis=0),
                    ),
                },
                charts=[
                    Line(
                        title="Meilleur score par modulo, face au hasard",
                        x_label="Modulo",
                        y_label="Score (−log₁₀ p)",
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
