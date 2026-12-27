"""Example of the `distribution` format, with parameters and reproducible draws."""

import numpy as np

from backend.formats import Distribution, Histogram, Lead, Measure, Output

LEAD = Lead(
    title="Une lettre d'ouverture est-elle plus fréquente dans ses sourates ?",
    hypothesis="On compare la part moyenne d'une lettre dans les sourates qu'elle ouvre et dans les autres, "
    "puis on refait la mesure en tirant au hasard le même nombre de sourates.\n\n"
    "La p-valeur vaut pour **une seule lettre choisie d'avance**. Tester plusieurs lettres "
    "demande une correction. *Piste d'exemple : elle sert à vérifier l'outil.*",
    family="frequency",
    origin="claude",
    parameters={"letter": "ق", "draws": 10000},
)


def compute(corpus, parameters) -> Output:
    letter, draws = parameters["letter"], parameters["draws"]
    if not 1 <= draws <= 1_000_000:
        raise ValueError("le nombre de tirages doit être compris entre 1 et 1 000 000")
    rate = corpus.rate(letter).to_numpy()
    having = np.isin(corpus.surahs, corpus.surahs_with(letter))
    k, n = int(having.sum()), len(rate)
    if k == 0:
        raise ValueError(f"« {letter} » n'ouvre aucune sourate")

    def gap(total):
        return total / k - (rate.sum() - total) / (n - k)

    observed = gap(rate[having].sum())
    simulated = np.array(
        [gap(rate[corpus.rng.choice(n, k, replace=False)].sum()) for _ in range(draws)]
    )
    # The +1 counts the observation among the draws: the p-value is never zero.
    p = (1 + (simulated >= observed - 1e-12).sum()) / (draws + 1)
    return Output(
        measures=[
            Measure("effect", observed, unit="points de %"),
            Measure("p_value", p),
            Measure("surahs_involved", k),
        ],
        results=[
            Distribution(
                "gaps",
                draws=simulated,
                observed=observed,
                charts=[
                    Histogram(
                        title=f"Écart obtenu au hasard pour {letter}",
                        x_label="Écart de part moyenne (points de %)",
                        y_label="Tirages",
                    )
                ],
            )
        ],
    )
