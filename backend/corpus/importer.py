"""Construit le corpus en base depuis sources/. Relançable : `python -m backend.corpus.importer`.

Les pistes et leurs exécutions sont conservées.
"""

import hashlib
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree

from alembic import command
from alembic.config import Config
from sqlalchemy import delete, insert, select
from sqlalchemy.orm import Session

from backend import base
from backend.corpus.donnees import NOMS_FR, OUVERTURES
from backend.corpus.lettres import LETTRES, Regles, compter, mots, squelette, toutes_les_regles
from backend.modeles import (
    CompteLettre,
    Convention,
    Mot,
    Ouverture,
    Sourate,
    Source,
    Texte,
    Verset,
)

TANZIL = base.SOURCES / "tanzil"
WARSH = base.SOURCES / "kfgqpc" / "warshData_v10.json"
MORPHOLOGIE = base.SOURCES / "qac" / "quranic-corpus-morphology-0.4.txt"


class CorpusInvalide(Exception):
    pass


def verifier(condition: bool, message: str) -> None:
    if not condition:
        raise CorpusInvalide(message)


@dataclass
class VersetLu:
    sourate: int
    numero: int
    contenu: str
    basmala: str | None = None
    mots: list[str] = field(default_factory=list)
    n_ouverture: int = 0  # nombre de mots, au début, qui sont des lettres d'ouverture


# --- Lecture des fichiers ----------------------------------------------------


def lire_tanzil(fichier: Path) -> list[VersetLu]:
    lignes = fichier.read_text(encoding="utf-8").splitlines()
    versets = []
    for ligne in lignes:
        if not ligne[:1].isdigit():
            continue
        sourate, numero, contenu = ligne.split("|", 2)
        versets.append(VersetLu(int(sourate), int(numero), contenu))
    verifier(len(versets) == 6236, f"{fichier.name} : {len(versets)} versets au lieu de 6236")

    # Tanzil colle la basmala au verset 1. Elle fait 4 mots, avec de légères variantes de signes.
    modele = squelette(versets[0].contenu)
    for v in versets:
        if v.numero == 1 and v.sourate not in (1, 9):
            morceaux = v.contenu.split(" ", 4)
            verifier(
                len(morceaux) == 5 and squelette("".join(morceaux[:4])) == modele,
                f"{fichier.name} : basmala introuvable au début de la sourate {v.sourate}",
            )
            v.basmala, v.contenu = " ".join(morceaux[:4]), morceaux[4]
    return versets


def lire_warsh(fichier: Path) -> list[VersetLu]:
    """Le numéro du verset, écrit en fin de texte, est gardé : il ne compte pas comme lettre."""
    versets = [
        VersetLu(int(v["sura_no"]), int(v["aya_no"]), v["aya_text"])
        for v in json.loads(fichier.read_text(encoding="utf-8-sig"))
    ]
    verifier(len(versets) == 6214, f"{fichier.name} : {len(versets)} versets au lieu de 6214")
    return versets


def reperer_ouvertures(versets: list[VersetLu]) -> None:
    """Marque les mots formés des lettres d'ouverture, qui peuvent s'étendre sur deux versets."""
    par_sourate = defaultdict(list)
    for v in versets:
        v.mots = mots(v.contenu)
        par_sourate[v.sourate].append(v)
    for sourate, attendu in OUVERTURES.items():
        lu = ""
        for v in par_sourate[sourate]:
            for mot in v.mots:
                if lu == attendu:
                    break
                lu += squelette(mot)
                v.n_ouverture += 1
            if len(lu) >= len(attendu):
                break
        verifier(lu == attendu, f"sourate {sourate} : ouverture « {lu} » au lieu de « {attendu} »")


_BUCKWALTER = dict(
    zip(
        "'|>&<}AbptvjHxd*rzs$SDTZEg_fqklmnhwYyFNKaui~o`{^#",
        "ءآأؤإئابةتثجحخدذرزسشصضطظعغـفقكلمنهوىي\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0670ٱ\u0653\u0654",
        strict=True,
    )
)


def _arabe(translitteration: str) -> str:
    return "".join(_BUCKWALTER.get(c, "") for c in translitteration)


def lire_morphologie(fichier: Path) -> dict[tuple[int, int], dict[int, dict[str, str | None]]]:
    """(sourate, verset) → position du mot → racine, lemme, catégorie du radical."""
    analyses: dict = defaultdict(dict)
    for ligne in fichier.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\((\d+):(\d+):(\d+):\d+\)\t[^\t]*\t([^\t]*)\t(.*)", ligne)
        if not m:
            continue
        s, v, position = int(m[1]), int(m[2]), int(m[3])
        analyse = analyses[s, v].setdefault(
            position, dict.fromkeys(("racine", "lemme", "categorie"))
        )
        traits = m[5].split("|")
        if "STEM" in traits:
            valeurs = dict(t.split(":", 1) for t in traits if ":" in t)
            analyse["categorie"] = valeurs.get("POS", m[4])
            analyse["lemme"] = _arabe(valeurs.get("LEM", "")) or None
            analyse["racine"] = _arabe(valeurs.get("ROOT", "")) or None
    verifier(bool(analyses), f"{fichier.name} : aucune ligne reconnue")
    return analyses


# --- Écriture en base --------------------------------------------------------


def _source(session: Session, fichier: Path, nom: str, url: str, licence: str) -> Source:
    source = session.scalar(select(Source).where(Source.nom == nom)) or Source(nom=nom)
    source.url, source.licence = url, licence
    source.sha256 = hashlib.sha256(fichier.read_bytes()).hexdigest()
    session.add(source)
    session.flush()
    return source


def importer_sourates(session: Session) -> None:
    fichier = TANZIL / "quran-data.xml"
    _source(
        session, fichier, "Tanzil, métadonnées", "https://tanzil.net/docs/quran_metadata", "CC BY"
    )
    for s in ElementTree.parse(fichier).iterfind("suras/sura"):
        numero = int(s.get("index"))
        session.merge(
            Sourate(
                numero=numero,
                nom_ar=s.get("name"),
                nom_fr=NOMS_FR[numero - 1],
                periode="mecquoise" if s.get("type") == "Meccan" else "medinoise",
                ordre_revelation=int(s.get("order")),
            )
        )
    for sourate, lettres in OUVERTURES.items():
        for position, lettre in enumerate(lettres, 1):
            session.merge(Ouverture(sourate=sourate, position=position, lettre=lettre))
    session.flush()


def importer_texte(
    session: Session, code: str, source: Source, versets: list[VersetLu], morphologie=None
) -> None:
    reperer_ouvertures(versets)
    texte = session.scalar(select(Texte).where(Texte.code == code)) or Texte(code=code)
    texte.source_id = source.id
    session.add(texte)
    session.flush()

    anciens = select(Verset.id).where(Verset.texte_id == texte.id)
    session.execute(delete(Mot).where(Mot.verset_id.in_(anciens)))
    session.execute(delete(Verset).where(Verset.texte_id == texte.id))

    ids = session.scalars(
        insert(Verset).returning(Verset.id, sort_by_parameter_order=True),
        [
            {
                "texte_id": texte.id,
                "sourate": v.sourate,
                "numero": v.numero,
                "contenu": v.contenu,
                "basmala": v.basmala,
            }
            for v in versets
        ],
    ).all()
    lignes, decales = [], []
    for id_, v in zip(ids, versets, strict=True):
        analyses = (morphologie or {}).get((v.sourate, v.numero), {})
        if analyses and len(analyses) != len(v.mots):
            decales.append(f"{v.sourate}:{v.numero}")
            analyses = {}
        vide = dict.fromkeys(("racine", "lemme", "categorie"))
        for position, forme in enumerate(v.mots, 1):
            lignes.append(
                {
                    "verset_id": id_,
                    "position": position,
                    "forme": forme,
                    "ouverture": position <= v.n_ouverture,
                    **analyses.get(position, vide),
                }
            )
    session.execute(insert(Mot), lignes)
    if decales:
        print(f"  {code} : découpage en mots différent, sans morphologie : {', '.join(decales)}")

    _compter(session, texte, versets)
    print(f"  {code} : {len(versets)} versets, {len(lignes)} mots")


def _compter(session: Session, texte: Texte, versets: list[VersetLu]) -> None:
    # Les règles s'appliquent signe par signe : on compte les signes une seule fois.
    contenus, basmalas, ouvertures = (
        defaultdict(Counter),
        defaultdict(Counter),
        defaultdict(Counter),
    )
    for v in versets:
        contenus[v.sourate].update(v.contenu)
        basmalas[v.sourate].update(v.basmala or "")
        for mot in v.mots[: v.n_ouverture]:
            ouvertures[v.sourate].update(mot)

    for regles in toutes_les_regles(avec_basmala=any(v.basmala for v in versets)):
        code = regles.code(texte.code)
        convention = session.scalar(select(Convention).where(Convention.code == code))
        if convention is None:
            convention = Convention(code=code, texte_id=texte.id, regles=regles.model_dump())
            session.add(convention)
            session.flush()
        session.execute(delete(CompteLettre).where(CompteLettre.convention_id == convention.id))
        table = regles.table()
        lignes = []
        for sourate, signes in contenus.items():
            n = compter(signes, table)
            if regles.basmala:
                n += compter(basmalas[sourate], table)
            n_ouverture = compter(ouvertures[sourate], table)
            lignes += [
                {
                    "convention_id": convention.id,
                    "sourate": sourate,
                    "lettre": lettre,
                    "n": n[lettre],
                    "n_ouverture": n_ouverture[lettre],
                }
                for lettre in LETTRES
            ]
        session.execute(insert(CompteLettre), lignes)


def controler(session: Session) -> None:
    ouvertures = session.scalars(select(Ouverture)).all()
    verifier(len(ouvertures) == 78, f"{len(ouvertures)} lettres d'ouverture au lieu de 78")
    verifier(len({o.sourate for o in ouvertures}) == 29, "il faut 29 sourates à lettres")
    for code in ("hafs-uthmani", "hafs-imlai"):
        for sourate in (42, 50):
            n = session.scalar(
                select(CompteLettre.n)
                .join(Convention)
                .where(
                    Convention.code == Regles().code(code),
                    CompteLettre.sourate == sourate,
                    CompteLettre.lettre == "ق",
                )
            )
            verifier(n == 57, f"{code}, sourate {sourate} : {n} qāf au lieu de 57")


def importer(session: Session) -> None:
    importer_sourates(session)
    morphologie = None
    if MORPHOLOGIE.exists():
        _source(
            session,
            MORPHOLOGIE,
            "Quranic Arabic Corpus 0.4",
            "https://corpus.quran.com/download/default.jsp",
            "GNU GPL",
        )
        morphologie = lire_morphologie(MORPHOLOGIE)
    for code, fichier, nom in (
        ("hafs-uthmani", "quran-uthmani.txt", "Tanzil, texte uthmani"),
        ("hafs-imlai", "quran-simple.txt", "Tanzil, texte simple (imlāʾī)"),
    ):
        source = _source(session, TANZIL / fichier, nom, "https://tanzil.net", "CC BY 3.0")
        importer_texte(session, code, source, lire_tanzil(TANZIL / fichier), morphologie)
        # L'analyse suit le découpage uthmani : les autres graphies restent sans morphologie.
        morphologie = None
    if WARSH.exists():
        source = _source(
            session,
            WARSH,
            "KFGQPC, Warsh v10",
            "https://github.com/ibnhazm/KFGQPC",
            "non indiquée, usage local",
        )
        importer_texte(session, "warsh", source, lire_warsh(WARSH))
    controler(session)


def migrer() -> None:
    command.upgrade(Config(base.RACINE / "alembic.ini"), "head")


if __name__ == "__main__":
    migrer()
    print("Import du corpus")
    with base.ouvrir_session() as session, session.begin():
        importer(session)
    print(
        "Contrôles réussis : 6 236 versets, 29 sourates à lettres, 78 lettres, 57 qāf en 42 et 50"
    )
