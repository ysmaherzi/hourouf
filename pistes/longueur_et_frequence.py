"""Exemple du format `points`."""

from scipy.stats import spearmanr

from backend.formats import Mesure, Nuage, Piste, Points, Sortie

PISTE = Piste(
    titre="Part d'une lettre selon la longueur de la sourate",
    hypothese="La part d'une lettre varie davantage dans les sourates courtes. Il faut en tenir "
    "compte avant de juger une sourate atypique.\n\n"
    "*Piste d'exemple : elle sert à vérifier l'outil.*",
    famille="frequence",
    origine="claude",
    parametres={"lettre": "ق"},
)


def calculer(corpus, parametres) -> Sortie:
    lettre = parametres["lettre"]
    taux, totaux = corpus.taux(lettre), corpus.totaux()
    avec = corpus.sourates_avec(lettre)
    ecarts = (taux - taux.median()).abs()
    test = spearmanr(totaux, ecarts)
    return Sortie(
        mesures=[
            Mesure("correlation_longueur_ecart", test.statistic),
            Mesure("p_valeur", test.pvalue),
        ],
        resultats=[
            Points(
                "sourates",
                points=[
                    {
                        "x": totaux[s],
                        "y": taux[s],
                        "etiquette": f"{s}. {corpus.infos.nom_fr[s]}",
                        "groupe": f"{lettre} en ouverture" if s in avec else "autres sourates",
                    }
                    for s in sorted(corpus.sourates, key=lambda s: s not in avec)
                ],
                graphiques=[
                    Nuage(
                        titre=f"Part de {lettre} et longueur de la sourate",
                        axe_x="Nombre de lettres",
                        axe_y="Part des lettres (%)",
                    )
                ],
            )
        ],
    )
