"""Tables de la base. Voir « Modèle de la base » dans CLAUDE.md."""

from datetime import UTC, datetime

from sqlalchemy import JSON, CheckConstraint, ForeignKey, Index, MetaData, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def maintenant() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds")


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_N_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


# --- Partie 1 : le corpus ---------------------------------------------------


class Source(Base):
    __tablename__ = "source"
    id: Mapped[int] = mapped_column(primary_key=True)
    nom: Mapped[str] = mapped_column(unique=True)
    url: Mapped[str]
    licence: Mapped[str]
    sha256: Mapped[str]


class Texte(Base):
    __tablename__ = "texte"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(unique=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("source.id"))
    source: Mapped[Source] = relationship()


class Sourate(Base):
    __tablename__ = "sourate"
    numero: Mapped[int] = mapped_column(primary_key=True)
    nom_ar: Mapped[str]
    nom_fr: Mapped[str]
    periode: Mapped[str]  # mecquoise, medinoise
    ordre_revelation: Mapped[int]


class Ouverture(Base):
    __tablename__ = "ouverture"
    sourate: Mapped[int] = mapped_column(ForeignKey("sourate.numero"), primary_key=True)
    position: Mapped[int] = mapped_column(primary_key=True)
    lettre: Mapped[str] = mapped_column(index=True)


class Verset(Base):
    __tablename__ = "verset"
    __table_args__ = (UniqueConstraint("texte_id", "sourate", "numero"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    texte_id: Mapped[int] = mapped_column(ForeignKey("texte.id"))
    sourate: Mapped[int] = mapped_column(ForeignKey("sourate.numero"))
    numero: Mapped[int]
    contenu: Mapped[str]
    basmala: Mapped[str | None]


class Mot(Base):
    __tablename__ = "mot"
    __table_args__ = (UniqueConstraint("verset_id", "position"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    verset_id: Mapped[int] = mapped_column(ForeignKey("verset.id", ondelete="CASCADE"))
    position: Mapped[int]
    forme: Mapped[str]
    ouverture: Mapped[bool] = mapped_column(default=False)  # fait partie des lettres d'ouverture
    racine: Mapped[str | None] = mapped_column(index=True)
    lemme: Mapped[str | None]
    categorie: Mapped[str | None]


class Convention(Base):
    __tablename__ = "convention"
    id: Mapped[int] = mapped_column(primary_key=True)
    texte_id: Mapped[int] = mapped_column(ForeignKey("texte.id"))
    code: Mapped[str] = mapped_column(unique=True)
    regles: Mapped[dict] = mapped_column(JSON)
    texte: Mapped[Texte] = relationship()


class CompteLettre(Base):
    __tablename__ = "compte_lettre"
    convention_id: Mapped[int] = mapped_column(ForeignKey("convention.id"), primary_key=True)
    sourate: Mapped[int] = mapped_column(ForeignKey("sourate.numero"), primary_key=True)
    lettre: Mapped[str] = mapped_column(primary_key=True)
    n: Mapped[int]
    n_ouverture: Mapped[int]  # part de n qui vient des lettres d'ouverture


# --- Partie 2 : les pistes et leurs résultats -------------------------------


class Piste(Base):
    __tablename__ = "piste"
    __table_args__ = (
        CheckConstraint("statut IN ('proposee', 'retenue', 'ecartee')", name="statut"),
        CheckConstraint("json_valid(parametres)", name="parametres"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(unique=True)
    titre: Mapped[str]
    hypothese: Mapped[str]
    famille: Mapped[str]
    origine: Mapped[str]
    statut: Mapped[str] = mapped_column(default="proposee", server_default="proposee")
    conclusion: Mapped[str | None]
    parametres: Mapped[dict] = mapped_column(JSON, default=dict, server_default="{}")
    cree_le: Mapped[str] = mapped_column(default=maintenant)


class Execution(Base):
    __tablename__ = "execution"
    __table_args__ = (
        CheckConstraint("etat IN ('en_attente', 'en_cours', 'terminee', 'erreur')", name="etat"),
        CheckConstraint("json_valid(parametres)", name="parametres"),
        Index(None, "piste_id"),
        Index(None, "etat"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    piste_id: Mapped[int] = mapped_column(ForeignKey("piste.id"))
    etat: Mapped[str] = mapped_column(default="en_attente", server_default="en_attente")
    parametres: Mapped[dict] = mapped_column(JSON, default=dict, server_default="{}")
    graine: Mapped[int | None]
    commit_git: Mapped[str | None]
    empreinte_corpus: Mapped[str | None]
    demande_le: Mapped[str] = mapped_column(default=maintenant)
    debut: Mapped[str | None]
    fin: Mapped[str | None]
    erreur: Mapped[str | None]

    piste: Mapped[Piste] = relationship()
    mesures: Mapped[list["Mesure"]] = relationship(order_by="Mesure.id")
    resultats: Mapped[list["Resultat"]] = relationship(order_by="Resultat.id")


class Mesure(Base):
    __tablename__ = "mesure"
    __table_args__ = (Index(None, "execution_id"), Index(None, "nom"))
    id: Mapped[int] = mapped_column(primary_key=True)
    execution_id: Mapped[int] = mapped_column(ForeignKey("execution.id", ondelete="CASCADE"))
    convention_id: Mapped[int | None] = mapped_column(ForeignKey("convention.id"))
    nom: Mapped[str]
    valeur: Mapped[float]
    unite: Mapped[str | None]
    convention: Mapped[Convention | None] = relationship()


class Resultat(Base):
    __tablename__ = "resultat"
    __table_args__ = (
        CheckConstraint("json_valid(donnees)", name="donnees"),
        Index(None, "execution_id"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    execution_id: Mapped[int] = mapped_column(ForeignKey("execution.id", ondelete="CASCADE"))
    nom: Mapped[str]
    format: Mapped[str]
    donnees: Mapped[dict] = mapped_column(JSON)
    graphiques: Mapped[list["Graphique"]] = relationship(order_by="Graphique.ordre")


class Graphique(Base):
    __tablename__ = "graphique"
    __table_args__ = (
        CheckConstraint("json_valid(options)", name="options"),
        Index(None, "resultat_id"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    resultat_id: Mapped[int] = mapped_column(ForeignKey("resultat.id", ondelete="CASCADE"))
    type: Mapped[str]
    titre: Mapped[str]
    options: Mapped[dict] = mapped_column(JSON, default=dict, server_default="{}")
    ordre: Mapped[int] = mapped_column(default=0, server_default="0")
