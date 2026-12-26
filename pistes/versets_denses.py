"""Exemple du format `passages`."""

from backend.formats import Mesure, Passages, Piste, Sortie, VuePassages

PISTE = Piste(
    titre="Versets où une lettre est la plus dense",
    hypothese="Vue d'ensemble, sans hypothèse testée : les versets où une lettre occupe la plus "
    "grande part, parmi ceux d'une longueur minimale. Les mots qui la contiennent sont "
    "surlignés.\n\n*Piste d'exemple : elle sert à vérifier l'outil.*",
    famille="texte",
    origine="claude",
    parametres={"lettre": "ق", "lettres_minimum": 30, "versets": 10},
)


def calculer(corpus, parametres) -> Sortie:
    lettre = parametres["lettre"]
    mots = corpus.mots[~corpus.mots.ouverture].copy()
    comptes = mots.forme.map(corpus.compter)
    mots["n"] = comptes.map(lambda c: c.get(lettre, 0))
    mots["total"] = comptes.map(lambda c: sum(c.values()))
    versets = mots.groupby(["sourate", "verset"])[["n", "total"]].sum()
    versets = versets[(versets.total >= parametres["lettres_minimum"]) & (versets.n > 0)]
    if versets.empty:
        raise ValueError("aucun verset ne remplit ces conditions")
    versets["part"] = 100 * versets.n / versets.total
    premiers = versets.sort_values("part", ascending=False, kind="stable").head(
        parametres["versets"]
    )
    porteurs = mots[mots.n > 0].groupby(["sourate", "verset"]).position.agg(list)
    return Sortie(
        mesures=[Mesure("part_max", premiers.part.iloc[0], unite="%")],
        resultats=[
            Passages(
                "versets",
                passages=[
                    {"texte": corpus.texte, "sourate": s, "verset": v, "mots": porteurs[s, v]}
                    for s, v in premiers.index
                ],
                graphiques=[VuePassages(titre=f"Versets où {lettre} est la plus dense")],
            )
        ],
    )
