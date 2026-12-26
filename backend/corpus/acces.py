"""Le `corpus` reçu par `calculer` : le texte et ses comptages, dans une convention donnée."""

import hashlib
from functools import cached_property

import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.corpus import lettres as L
from backend.modeles import CompteLettre, Convention, Mot, Ouverture, Sourate, Source, Verset

CONVENTION_DEFAUT = L.Regles().code("hafs-uthmani")


def empreinte(session: Session) -> str:
    """Change dès qu'un fichier source change."""
    sources = session.execute(select(Source.nom, Source.sha256).order_by(Source.nom)).all()
    return hashlib.sha256(repr([tuple(s) for s in sources]).encode()).hexdigest()


class Corpus:
    def __init__(self, session: Session, convention: str | None = None, graine: int | None = None):
        convention = convention or CONVENTION_DEFAUT
        ligne = session.scalar(select(Convention).where(Convention.code == convention))
        if ligne is None:
            raise ValueError(f"convention inconnue : {convention}")
        self._session = session
        self._graine = graine
        self._id, self._texte_id = ligne.id, ligne.texte_id
        self.convention = ligne.code
        self.regles = L.Regles(**ligne.regles)
        self.texte = ligne.texte.code
        self._table = self.regles.table()
        self.rng = np.random.default_rng(graine)  # à utiliser pour tout tirage aléatoire

    def _lire(self, requete) -> pd.DataFrame:
        resultat = self._session.execute(requete)
        return pd.DataFrame(resultat.all(), columns=list(resultat.keys()))

    # --- Sourates et ouvertures

    @cached_property
    def infos(self) -> pd.DataFrame:
        """nom_ar, nom_fr, periode, ordre_revelation, par numéro de sourate."""
        return self._lire(select(Sourate.__table__).order_by(Sourate.numero)).set_index("numero")

    @property
    def sourates(self) -> list[int]:
        return self.infos.index.tolist()

    @cached_property
    def ouvertures(self) -> dict[int, str]:
        """Sourate → ses lettres d'ouverture, ex. {2: "الم", …}."""
        lignes = self._lire(
            select(Ouverture.__table__).order_by(Ouverture.sourate, Ouverture.position)
        )
        return lignes.groupby("sourate")["lettre"].agg("".join).to_dict()

    @property
    def lettres_ouverture(self) -> list[str]:
        presentes = set("".join(self.ouvertures.values()))
        return [lettre for lettre in L.ALPHABET if lettre in presentes]

    def sourates_avec(self, lettre: str) -> list[int]:
        return [s for s, lettres in self.ouvertures.items() if lettre in lettres]

    # --- Comptages. Les lettres d'ouverture sont exclues sauf demande contraire.

    @cached_property
    def _comptes(self) -> pd.DataFrame:
        return self._lire(
            select(CompteLettre.__table__).where(CompteLettre.convention_id == self._id)
        )

    def comptes(self, *, ouvertures: bool = False) -> pd.DataFrame:
        """Une ligne par sourate, une colonne par lettre."""
        c = self._comptes
        n = c["n"] if ouvertures else c["n"] - c["n_ouverture"]
        table = c.assign(n=n).pivot(index="sourate", columns="lettre", values="n")
        return table[list(L.LETTRES)]

    def totaux(self, *, ouvertures: bool = False) -> pd.Series:
        """Nombre de lettres de chaque sourate."""
        return self.comptes(ouvertures=ouvertures).sum(axis=1)

    def taux(self, lettre: str, *, ouvertures: bool = False) -> pd.Series:
        """Part de la lettre dans chaque sourate, en %."""
        if lettre not in L.LETTRES or len(lettre) != 1:
            raise ValueError(f"« {lettre} » n'est pas une lettre comptée ({L.LETTRES})")
        comptes = self.comptes(ouvertures=ouvertures)
        return 100 * comptes[lettre] / comptes.sum(axis=1)

    def compter(self, texte: str) -> dict[str, int]:
        """Lettres d'un texte quelconque, dans la convention du corpus."""
        return dict(L.compter(texte, self._table))

    # --- Texte

    @cached_property
    def versets(self) -> pd.DataFrame:
        """id, sourate, numero, contenu, basmala."""
        return self._lire(
            select(Verset.id, Verset.sourate, Verset.numero, Verset.contenu, Verset.basmala)
            .where(Verset.texte_id == self._texte_id)
            .order_by(Verset.sourate, Verset.numero)
        )

    @cached_property
    def mots(self) -> pd.DataFrame:
        """sourate, verset, position, forme, ouverture, racine, lemme, categorie."""
        return self._lire(
            select(
                Verset.sourate,
                Verset.numero.label("verset"),
                Mot.position,
                Mot.forme,
                Mot.ouverture,
                Mot.racine,
                Mot.lemme,
                Mot.categorie,
            )
            .join(Verset, Mot.verset_id == Verset.id)
            .where(Verset.texte_id == self._texte_id)
            .order_by(Verset.sourate, Verset.numero, Mot.position)
        )

    # --- Autres conventions

    @property
    def conventions(self) -> list[str]:
        """Codes de toutes les conventions, tous textes confondus."""
        return list(self._session.scalars(select(Convention.code).order_by(Convention.id)))

    def avec(self, convention: str) -> "Corpus":
        return Corpus(self._session, convention, self._graine)
