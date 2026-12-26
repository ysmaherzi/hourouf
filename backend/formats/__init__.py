"""Ce qu'une piste déclare et renvoie.

`Piste`, `Mesure`, `Sortie`, puis un modèle `Donnees…` par format de résultat et
une fonction du même nom que le format (`Serie`, `Matrice`…) pour l'écrire
simplement. Tout est validé ici, avant d'entrer en base.
"""

import math
from typing import Annotated, Any, Literal

import numpy as np
import pandas as pd
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, model_validator


def _natif(valeur: Any) -> Any:
    """NumPy et pandas vers des types JSON ; NaN et infinis deviennent null."""
    if isinstance(valeur, (np.ndarray, pd.Series, pd.Index)):
        valeur = valeur.tolist()
    elif isinstance(valeur, np.generic):
        valeur = valeur.item()
    if valeur is pd.NA or (isinstance(valeur, float) and not math.isfinite(valeur)):
        return None
    if isinstance(valeur, (list, tuple, range)):
        return [_natif(v) for v in valeur]
    if isinstance(valeur, dict):
        return {k: _natif(v) for k, v in valeur.items()}
    return valeur


class Modele(BaseModel):
    model_config = ConfigDict(extra="forbid")


Nombre = float | None
Cellule = str | int | float | bool | None


# --- Données, une classe par format -----------------------------------------


class Trace(Modele):
    nom: str
    y: list[Nombre]


class DonneesSerie(Modele):
    x: list[str | int | float]
    series: list[Trace] = Field(min_length=1)

    @model_validator(mode="after")
    def _longueurs(self):
        for s in self.series:
            if len(s.y) != len(self.x):
                raise ValueError(f"série « {s.nom} » : {len(s.y)} valeurs pour {len(self.x)} x")
        return self


class DonneesDistribution(Modele):
    bornes: list[float]
    effectifs: list[int]
    observe: float | None = None

    @model_validator(mode="after")
    def _bornes(self):
        if len(self.bornes) != len(self.effectifs) + 1:
            raise ValueError("il faut une borne de plus que d'effectifs")
        return self


class DonneesMatrice(Modele):
    lignes: list[str]
    colonnes: list[str]
    valeurs: list[list[Nombre]]

    @model_validator(mode="after")
    def _taille(self):
        if len(self.valeurs) != len(self.lignes) or any(
            len(v) != len(self.colonnes) for v in self.valeurs
        ):
            raise ValueError("la taille de valeurs ne correspond pas aux lignes et colonnes")
        return self


class Point(Modele):
    x: float
    y: float
    etiquette: str = ""
    groupe: str = ""


class DonneesPoints(Modele):
    points: list[Point]


class Noeud(Modele):
    id: str
    poids: float = 1
    groupe: str = ""


class Lien(Modele):
    source: str
    cible: str
    poids: float = 1


class DonneesReseau(Modele):
    noeuds: list[Noeud]
    liens: list[Lien]

    @model_validator(mode="after")
    def _extremites(self):
        ids = {n.id for n in self.noeuds}
        for lien in self.liens:
            if not {lien.source, lien.cible} <= ids:
                raise ValueError(f"lien vers un nœud inconnu : {lien.source} – {lien.cible}")
        return self


class DonneesTableau(Modele):
    colonnes: list[str]
    lignes: list[list[Cellule]]

    @model_validator(mode="after")
    def _largeur(self):
        if any(len(ligne) != len(self.colonnes) for ligne in self.lignes):
            raise ValueError("chaque ligne doit avoir autant de cellules que de colonnes")
        return self


class Passage(Modele):
    texte: str  # code du texte, ex. hafs-uthmani
    sourate: int
    verset: int
    mots: list[int] = []  # positions des mots à surligner, à partir de 1


class DonneesPassages(Modele):
    passages: list[Passage]


FormatResultat = Literal[
    "serie", "distribution", "matrice", "points", "reseau", "tableau", "passages"
]
TypeGraphique = Literal[
    "barres", "courbe", "radar", "histogramme", "chaleur", "nuage", "reseau", "tableau", "passages"
]

# Le premier type est utilisé quand la piste n'en choisit pas.
GRAPHES_POSSIBLES: dict[str, tuple[str, ...]] = {
    "serie": ("barres", "courbe", "radar"),
    "distribution": ("histogramme",),
    "matrice": ("chaleur", "barres"),
    "points": ("nuage",),
    "reseau": ("reseau",),
    "tableau": ("tableau",),
    "passages": ("passages",),
}


# --- Graphiques --------------------------------------------------------------


class OptionsGraphique(Modele):
    axe_x: str | None = None
    axe_y: str | None = None
    unite: str | None = None
    empile: bool = False
    milieu: float | None = None  # chaleur : valeur neutre, avec deux teintes de part et d'autre


class Graphique(Modele):
    type: TypeGraphique
    titre: str
    options: OptionsGraphique = OptionsGraphique()


def _graphique(type_: str):
    def fabrique(titre: str, **options: Any) -> Graphique:
        return Graphique(type=type_, titre=titre, options=OptionsGraphique(**options))

    return fabrique


Barres = _graphique("barres")
Courbe = _graphique("courbe")
Radar = _graphique("radar")
Histogramme = _graphique("histogramme")
Chaleur = _graphique("chaleur")
Nuage = _graphique("nuage")
GrapheReseau = _graphique("reseau")
VueTableau = _graphique("tableau")
VuePassages = _graphique("passages")


# --- Résultats ---------------------------------------------------------------


class _Resultat(Modele):
    nom: str
    graphiques: list[Graphique] = []

    @model_validator(mode="after")
    def _graphiques(self):
        possibles = GRAPHES_POSSIBLES[self.format]
        if not self.graphiques:
            self.graphiques = [Graphique(type=possibles[0], titre=self.nom)]
        for g in self.graphiques:
            if g.type not in possibles:
                raise ValueError(f"« {g.type} » ne sait pas afficher le format « {self.format} »")
        return self


class ResultatSerie(_Resultat):
    format: Literal["serie"] = "serie"
    donnees: DonneesSerie


class ResultatDistribution(_Resultat):
    format: Literal["distribution"] = "distribution"
    donnees: DonneesDistribution


class ResultatMatrice(_Resultat):
    format: Literal["matrice"] = "matrice"
    donnees: DonneesMatrice


class ResultatPoints(_Resultat):
    format: Literal["points"] = "points"
    donnees: DonneesPoints


class ResultatReseau(_Resultat):
    format: Literal["reseau"] = "reseau"
    donnees: DonneesReseau


class ResultatTableau(_Resultat):
    format: Literal["tableau"] = "tableau"
    donnees: DonneesTableau


class ResultatPassages(_Resultat):
    format: Literal["passages"] = "passages"
    donnees: DonneesPassages


Resultat = Annotated[
    ResultatSerie
    | ResultatDistribution
    | ResultatMatrice
    | ResultatPoints
    | ResultatReseau
    | ResultatTableau
    | ResultatPassages,
    Field(discriminator="format"),
]

Graphiques = list[Graphique] | None


def Serie(nom: str, *, x, y=None, series: dict | None = None, graphiques: Graphiques = None):
    """Une série (`y`) ou plusieurs (`series={"nom": valeurs}`) sur le même axe x."""
    if (y is None) == (series is None):
        raise ValueError("donner soit y, soit series")
    toutes = series if series is not None else {nom: y}
    donnees = {
        "x": _natif(x),
        "series": [{"nom": n, "y": _natif(v)} for n, v in toutes.items()],
    }
    return ResultatSerie(nom=nom, donnees=donnees, graphiques=graphiques or [])


def Distribution(
    nom: str, *, tirages, observe=None, classes: int = 50, graphiques: Graphiques = None
):
    """Agrège les tirages en histogramme : seuls les effectifs sont stockés."""
    effectifs, bornes = np.histogram(np.asarray(tirages, dtype=float), bins=classes)
    donnees = {
        "bornes": _natif(bornes),
        "effectifs": _natif(effectifs),
        "observe": _natif(observe),
    }
    return ResultatDistribution(nom=nom, donnees=donnees, graphiques=graphiques or [])


def Matrice(nom: str, *, lignes, colonnes, valeurs, graphiques: Graphiques = None):
    donnees = {
        "lignes": [str(v) for v in lignes],
        "colonnes": [str(v) for v in colonnes],
        "valeurs": _natif(np.asarray(valeurs, dtype=float)),
    }
    return ResultatMatrice(nom=nom, donnees=donnees, graphiques=graphiques or [])


def Points(nom: str, *, points: list[dict], graphiques: Graphiques = None):
    return ResultatPoints(nom=nom, donnees={"points": _natif(points)}, graphiques=graphiques or [])


def Reseau(nom: str, *, noeuds: list[dict], liens: list[dict], graphiques: Graphiques = None):
    donnees = {"noeuds": _natif(noeuds), "liens": _natif(liens)}
    return ResultatReseau(nom=nom, donnees=donnees, graphiques=graphiques or [])


def Tableau(nom: str, *, colonnes, lignes, graphiques: Graphiques = None):
    donnees = {"colonnes": list(colonnes), "lignes": _natif(list(lignes))}
    return ResultatTableau(nom=nom, donnees=donnees, graphiques=graphiques or [])


def Passages(nom: str, *, passages: list[dict], graphiques: Graphiques = None):
    donnees = {"passages": _natif(passages)}
    return ResultatPassages(nom=nom, donnees=donnees, graphiques=graphiques or [])


# --- Piste et sortie ---------------------------------------------------------


class Piste(Modele):
    titre: str
    hypothese: str
    famille: str
    origine: Literal["claude", "litterature", "utilisateur"]
    statut: Literal["proposee", "retenue", "ecartee"] = "proposee"
    conclusion: str | None = None
    # Paramètres modifiables avant de lancer, avec leur valeur par défaut.
    parametres: dict[str, str | int | float | bool] = {}

    @model_validator(mode="after")
    def _reserve(self):
        if "convention" in self.parametres:
            raise ValueError("« convention » est un paramètre commun à toutes les pistes")
        return self


class Mesure(Modele):
    nom: str
    valeur: Annotated[float, BeforeValidator(_natif)]
    unite: str | None = None
    convention: str | None = None  # code ; par défaut, celle de l'exécution

    def __init__(self, nom: str, valeur: Any, unite: str | None = None, **reste: Any):
        super().__init__(nom=nom, valeur=valeur, unite=unite, **reste)


class Sortie(Modele):
    mesures: list[Mesure] = []
    resultats: list[Resultat] = []

    @model_validator(mode="after")
    def _noms_uniques(self):
        cles = [(m.nom, m.convention) for m in self.mesures]
        if len(cles) != len(set(cles)):
            raise ValueError("deux mesures portent le même nom et la même convention")
        return self
