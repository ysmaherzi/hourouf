"""Exemple du format `tableau`."""

from backend.formats import Mesure, Piste, Sortie, Tableau, VueTableau

PISTE = Piste(
    titre="Effet de la convention sur un comptage",
    hypothese="Le nombre d'occurrences d'une lettre dans une sourate dépend de la façon de "
    "compter. Un comptage donné sans sa convention n'est pas interprétable.\n\n"
    "Toutes les conventions sont calculées, quelle que soit celle choisie au lancement. "
    "*Piste d'exemple : elle sert à vérifier l'outil.*",
    famille="graphie",
    origine="claude",
    parametres={"lettre": "ا", "sourate": 2},
)


def calculer(corpus, parametres) -> Sortie:
    lettre, sourate = parametres["lettre"], parametres["sourate"]
    lignes = []
    for code in corpus.conventions:
        c = corpus.avec(code)
        r = c.regles
        lignes.append(
            [
                c.texte,
                r.hamza,
                "oui" if r.alif_suscrit else "non",
                r.ta_marbuta,
                "oui" if r.basmala else "non",
                c.comptes(ouvertures=True).at[sourate, lettre],
            ]
        )
    n = [ligne[-1] for ligne in lignes]
    return Sortie(
        mesures=[
            Mesure("compte_min", min(n)),
            Mesure("compte_max", max(n)),
            Mesure("conventions", len(n)),
        ],
        resultats=[
            Tableau(
                "comptages",
                colonnes=["Texte", "Hamza", "Alif suscrit", "Tāʾ marbūṭa", "Basmala", "Nombre"],
                lignes=lignes,
                graphiques=[VueTableau(titre=f"Nombre de {lettre} dans la sourate {sourate}")],
            )
        ],
    )
