"""Exemple du format `serie`."""

from scipy.stats import mannwhitneyu

from backend.formats import Barres, Mesure, Piste, Serie, Sortie

PISTE = Piste(
    titre="Fréquence du qāf par sourate",
    hypothese="Le qāf est plus fréquent dans les sourates qui l'ont en ouverture.\n\n"
    "Les lettres d'ouverture elles-mêmes sont exclues du comptage. "
    "*Piste d'exemple : elle sert à vérifier l'outil.*",
    famille="frequence",
    origine="litterature",
)


def calculer(corpus, parametres) -> Sortie:
    taux = corpus.taux("ق")
    avec = taux.index.isin(corpus.sourates_avec("ق"))
    test = mannwhitneyu(taux[avec], taux[~avec], alternative="greater")
    return Sortie(
        mesures=[
            Mesure("taux_sourate_50", taux[50], unite="%"),
            Mesure("effet", taux[avec].mean() - taux[~avec].mean(), unite="points de %"),
            Mesure("p_valeur", test.pvalue),
        ],
        resultats=[
            Serie(
                "taux",
                x=corpus.sourates,
                series={
                    "qāf en ouverture": taux.where(avec),
                    "autres sourates": taux.where(~avec),
                },
                graphiques=[
                    Barres(
                        titre="Part du qāf par sourate",
                        axe_x="Sourate",
                        axe_y="Part des lettres",
                        unite="%",
                        empile=True,
                    )
                ],
            ),
        ],
    )
