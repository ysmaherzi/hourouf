import pytest
from sqlalchemy import func, select

from backend.corpus import importer
from backend.corpus import lettres as L
from backend.corpus.acces import Corpus
from backend.modeles import CompteLettre, Convention, Mot, Texte, Verset


@pytest.mark.parametrize(
    ("code", "fichier"),
    [("hafs-uthmani", "quran-uthmani.txt"), ("hafs-imlai", "quran-simple.txt")],
)
def test_texte_identique_a_la_source(session, code, fichier):
    lignes = (importer.TANZIL / fichier).read_text(encoding="utf-8").splitlines()
    source = [ligne for ligne in lignes if ligne[:1].isdigit()]
    versets = session.scalars(
        select(Verset)
        .join(Texte, Verset.texte_id == Texte.id)
        .where(Texte.code == code)
        .order_by(Verset.sourate, Verset.numero)
    ).all()
    assert [
        f"{v.sourate}|{v.numero}|" + (f"{v.basmala} " if v.basmala else "") + v.contenu
        for v in versets
    ] == source
    assert sum(v.basmala is not None for v in versets) == 112


@pytest.mark.parametrize(
    ("regles", "attendu"),
    [
        ({}, {"ا": 2, "و": 1, "ي": 1, "ت": 1, "ء": 1}),
        ({"hamza": "distincte"}, {"ا": 1, "ء": 5, "ت": 1}),
        ({"hamza": "alif"}, {"ا": 6, "ت": 1}),
        ({"ta_marbuta": "ha"}, {"ا": 2, "و": 1, "ي": 1, "ه": 1, "ء": 1}),
        ({"alif_suscrit": True}, {"ا": 3, "و": 1, "ي": 1, "ت": 1, "ء": 1}),
    ],
)
def test_regles(regles, attendu):
    # أ, ؤ, ئ, ء, آ, ة et un alif suscrit
    assert L.compter("أؤئءآة\u0670", L.Regles(**regles).table()) == attendu


def test_nombre_de_conventions(session):
    n = session.scalar(
        select(func.count()).select_from(Convention).join(Texte).where(Texte.code != "warsh")
    )
    assert n == 48


def test_borne_connue_des_alifs_de_la_sourate_2(session):
    assert Corpus(session).comptes(ouvertures=True).at[2, "ا"] == 4214


def test_comptages_en_base_egaux_au_comptage_direct(session):
    for code in ("hafs-uthmani", "hafs-imlai"):
        regles = L.Regles(hamza="distincte", alif_suscrit=True, ta_marbuta="ha", basmala=True)
        c = Corpus(session, regles.code(code))
        v = c.versets[c.versets.sourate == 19]
        direct = L.compter("".join(v.contenu) + v.basmala.iloc[0], regles.table())
        lus = c.comptes(ouvertures=True).loc[19]
        assert {k: n for k, n in lus.items() if n} == dict(direct)


def test_ouvertures_exclues_par_defaut(session):
    c = Corpus(session)
    assert c.comptes(ouvertures=True).at[50, "ق"] == 57
    assert c.comptes().at[50, "ق"] == 56
    assert c.comptes().at[42, "ق"] == 56  # le qāf est au verset 2
    assert (c.totaux(ouvertures=True) - c.totaux()).sum() == 78
    assert c.taux("ق")[50] == pytest.approx(100 * 56 / c.totaux()[50])


def test_mots_ouverture(session):
    c = Corpus(session)
    formes = c.mots[c.mots.ouverture]
    assert len(formes) == 30  # 29 sourates, dont la 42 en deux mots
    assert "".join(formes.forme.map(L.squelette)) == "".join(c.ouvertures.values())


def test_indices_designent_les_bons_signes():
    texte = "قٓ ۚ وَٱلْقُرْءَانِ"
    assert [texte[i] for i in L.indices(texte, "ق", L.Regles().table())] == ["ق", "ق"]


def test_reimport_garde_les_conventions(session):
    avant = dict(session.execute(select(Convention.code, Convention.id)).all())
    n_mots = session.scalar(select(func.count()).select_from(Mot))
    n_comptes = session.scalar(select(func.count()).select_from(CompteLettre))
    session.commit()
    importer.importer(session)
    session.commit()
    assert dict(session.execute(select(Convention.code, Convention.id)).all()) == avant
    assert session.scalar(select(func.count()).select_from(Mot)) == n_mots
    assert session.scalar(select(func.count()).select_from(CompteLettre)) == n_comptes


def test_lecture_morphologie(tmp_path):
    fichier = tmp_path / "m.txt"
    fichier.write_text(
        "# commentaire\nLOCATION\tFORM\tTAG\tFEATURES\n"
        "(1:1:1:1)\tbi\tP\tPREFIX|bi+\n"
        "(1:1:1:2)\tsomi\tN\tSTEM|POS:N|LEM:{som|ROOT:smw|M|GEN\n",
        encoding="utf-8",
    )
    assert importer.lire_morphologie(fichier) == {
        (1, 1): {1: {"racine": "سمو", "lemme": "ٱسْم", "categorie": "N"}}
    }
