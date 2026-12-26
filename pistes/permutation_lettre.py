"""Exemple du format `distribution`, avec paramètres et tirages reproductibles."""

import numpy as np

from backend.formats import Distribution, Histogramme, Mesure, Piste, Sortie

PISTE = Piste(
    titre="Une lettre d'ouverture est-elle plus fréquente dans ses sourates ?",
    hypothese="On compare la part moyenne d'une lettre dans les sourates qu'elle ouvre et dans "
    "les autres, puis on refait la mesure en tirant au hasard le même nombre de sourates.\n\n"
    "La p-valeur vaut pour **une seule lettre choisie d'avance**. Tester plusieurs lettres "
    "demande une correction. *Piste d'exemple : elle sert à vérifier l'outil.*",
    famille="frequence",
    origine="claude",
    parametres={"lettre": "ق", "tirages": 10000},
)


def calculer(corpus, parametres) -> Sortie:
    lettre, tirages = parametres["lettre"], parametres["tirages"]
    if not 1 <= tirages <= 1_000_000:
        raise ValueError("tirages doit être compris entre 1 et 1 000 000")
    taux = corpus.taux(lettre).to_numpy()
    avec = np.isin(corpus.sourates, corpus.sourates_avec(lettre))
    k, n = int(avec.sum()), len(taux)
    if k == 0:
        raise ValueError(f"« {lettre} » n'ouvre aucune sourate")

    def ecart(somme):
        return somme / k - (taux.sum() - somme) / (n - k)

    observe = ecart(taux[avec].sum())
    simules = np.array(
        [ecart(taux[corpus.rng.choice(n, k, replace=False)].sum()) for _ in range(tirages)]
    )
    # Le +1 compte l'observation parmi les tirages : la p-valeur n'est jamais nulle.
    p = (1 + (simules >= observe - 1e-12).sum()) / (tirages + 1)
    return Sortie(
        mesures=[
            Mesure("effet", observe, unite="points de %"),
            Mesure("p_valeur", p),
            Mesure("sourates_concernees", k),
        ],
        resultats=[
            Distribution(
                "ecarts",
                tirages=simules,
                observe=observe,
                graphiques=[
                    Histogramme(
                        titre=f"Écart obtenu au hasard pour {lettre}",
                        axe_x="Écart de part moyenne (points de %)",
                        axe_y="Tirages",
                    )
                ],
            )
        ],
    )
