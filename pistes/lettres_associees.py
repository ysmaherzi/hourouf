"""Exemple du format `reseau`."""

from collections import Counter
from itertools import combinations

from backend.formats import GrapheReseau, Mesure, Piste, Reseau, Sortie

PISTE = Piste(
    titre="Lettres qui s'ouvrent ensemble",
    hypothese="Vue d'ensemble, sans hypothèse testée : deux lettres sont reliées quand elles "
    "figurent dans l'ouverture d'une même sourate.\n\n"
    "*Piste d'exemple : elle sert à vérifier l'outil.*",
    famille="structure",
    origine="claude",
)


def calculer(corpus, parametres) -> Sortie:
    presence, paires = Counter(), Counter()
    for lettres in corpus.ouvertures.values():
        uniques = sorted(set(lettres))
        presence.update(uniques)
        paires.update(combinations(uniques, 2))
    return Sortie(
        mesures=[
            Mesure("lettres_distinctes", len(presence)),
            Mesure("paires_distinctes", len(paires)),
        ],
        resultats=[
            Reseau(
                "associations",
                noeuds=[{"id": lettre, "poids": n} for lettre, n in presence.items()],
                liens=[{"source": a, "cible": b, "poids": n} for (a, b), n in paires.items()],
                graphiques=[GrapheReseau(titre="Lettres présentes dans une même ouverture")],
            )
        ],
    )
