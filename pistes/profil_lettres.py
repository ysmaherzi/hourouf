"""Exemple du format `matrice`."""

from backend.formats import Chaleur, Matrice, Mesure, Piste, Sortie

PISTE = Piste(
    titre="Profil des lettres d'ouverture dans les 29 sourates",
    hypothese="Vue d'ensemble, sans hypothèse testée : la part de chacune des lettres d'ouverture "
    "dans chacune des sourates à lettres, rapportée à sa part moyenne dans les 114 sourates. "
    "1 signifie « comme la moyenne ».\n\n*Piste d'exemple : elle sert à vérifier l'outil.*",
    famille="frequence",
    origine="claude",
)


def calculer(corpus, parametres) -> Sortie:
    lettres, sourates = corpus.lettres_ouverture, list(corpus.ouvertures)
    rapports = []
    for lettre in lettres:
        taux = corpus.taux(lettre)
        rapports.append((taux[sourates] / taux.mean()).tolist())
    return Sortie(
        mesures=[Mesure("rapport_max", max(map(max, rapports)))],
        resultats=[
            Matrice(
                "rapports",
                lignes=lettres,
                colonnes=sourates,
                valeurs=rapports,
                graphiques=[
                    Chaleur(
                        titre="Part de la lettre, rapportée à sa moyenne",
                        axe_x="Sourate",
                        axe_y="Lettre",
                        milieu=1,
                    )
                ],
            )
        ],
    )
