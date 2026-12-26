"""Réponses de l'API. Les types TypeScript du site en sont générés (`make types`)."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from backend import formats
from backend.corpus.lettres import Regles

Etat = Literal["en_attente", "en_cours", "terminee", "erreur"]
Statut = Literal["proposee", "retenue", "ecartee"]
Parametres = dict[str, str | int | float | bool]


class Lu(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ExecutionResume(Lu):
    id: int
    etat: Etat
    parametres: Parametres
    graine: int | None
    commit_git: str | None
    empreinte_corpus: str | None
    demande_le: str
    debut: str | None
    fin: str | None
    erreur: str | None


class MesureLue(BaseModel):
    nom: str
    valeur: float
    unite: str | None
    convention: str | None


class PisteResume(Lu):
    slug: str
    titre: str
    famille: str
    origine: str
    statut: Statut
    cree_le: str
    derniere: ExecutionResume | None
    mesures: list[MesureLue]  # de la dernière exécution terminée


class PisteDetail(Lu):
    slug: str
    titre: str
    hypothese: str
    famille: str
    origine: str
    statut: Statut
    conclusion: str | None
    parametres: Parametres
    cree_le: str
    executions: list[ExecutionResume]


class GraphiqueLu(BaseModel):
    id: int
    type: formats.TypeGraphique
    titre: str
    options: formats.OptionsGraphique


class _ResultatLu(BaseModel):
    id: int
    nom: str
    graphiques: list[GraphiqueLu]
    types_possibles: list[formats.TypeGraphique]


class SerieLue(_ResultatLu):
    format: Literal["serie"]
    donnees: formats.DonneesSerie


class DistributionLue(_ResultatLu):
    format: Literal["distribution"]
    donnees: formats.DonneesDistribution


class MatriceLue(_ResultatLu):
    format: Literal["matrice"]
    donnees: formats.DonneesMatrice


class PointsLus(_ResultatLu):
    format: Literal["points"]
    donnees: formats.DonneesPoints


class ReseauLu(_ResultatLu):
    format: Literal["reseau"]
    donnees: formats.DonneesReseau


class TableauLu(_ResultatLu):
    format: Literal["tableau"]
    donnees: formats.DonneesTableau


class PassagesLus(_ResultatLu):
    format: Literal["passages"]
    donnees: formats.DonneesPassages


ResultatLu = Annotated[
    SerieLue | DistributionLue | MatriceLue | PointsLus | ReseauLu | TableauLu | PassagesLus,
    Field(discriminator="format"),
]


class ExecutionDetail(ExecutionResume):
    mesures: list[MesureLue]
    resultats: list[ResultatLu]


class Demande(BaseModel):
    model_config = ConfigDict(extra="forbid")
    parametres: Parametres = {}
    graine: int | None = Field(default=None, ge=0)


class LigneComparaison(BaseModel):
    slug: str
    titre: str
    execution_id: int
    derniere: bool  # dernière exécution terminée de la piste
    fin: str | None
    parametres: Parametres
    convention: str | None
    valeur: float
    unite: str | None


class ConventionLue(Lu):
    code: str
    texte: str
    regles: Regles


class SourateLue(Lu):
    numero: int
    nom_ar: str
    nom_fr: str
    periode: Literal["mecquoise", "medinoise"]
    ordre_revelation: int
    ouverture: str | None


class VersetLu(BaseModel):
    sourate: int
    numero: int
    contenu: str
    basmala: str | None
    surlignes: list[int]  # positions, dans contenu, des signes à surligner
    surlignes_basmala: list[int]


class CompteLu(BaseModel):
    lettre: str
    n: int
    n_ouverture: int


class PageSourate(BaseModel):
    sourate: SourateLue
    convention: str
    source: str
    source_url: str
    licence: str
    versets: list[VersetLu]
    comptes: list[CompteLu]


class MotLu(BaseModel):
    position: int
    forme: str


class PassageLu(BaseModel):
    texte: str
    sourate: int
    verset: int
    mots: list[MotLu]


class EtatOutil(BaseModel):
    worker_actif: bool
    en_attente: int
    en_cours: int
