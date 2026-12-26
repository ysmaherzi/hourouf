import shutil

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from backend import base, chargement
from backend.api import app
from backend.modeles import Execution
from backend.worker import __main__ as worker
from backend.worker import verrou

client = TestClient(app)
BONNE = "return Sortie(mesures=[Mesure('m', corpus.rng.random())], resultats=[Serie('s', x=[1], y=[2])])"


def charger(*slugs):
    with base.ouvrir_session() as s, s.begin():
        return chargement.synchroniser_tout(s, list(slugs))


def lancer(slug, **corps):
    reponse = client.post(f"/api/pistes/{slug}/executions", json=corps)
    assert reponse.status_code == 201, reponse.text
    return reponse.json()["id"]


def vider():
    while (id_ := worker.prendre()) is not None:
        worker.calculer(id_)


def lire(id_):
    return client.get(f"/api/executions/{id_}").json()


def test_cycle_complet_et_graine(ecrire_piste):
    ecrire_piste("bonne", BONNE)
    assert charger("bonne") == {}
    a, b, c = (lancer("bonne", graine=g) for g in (1, 1, 2))
    assert lire(a)["etat"] == "en_attente"
    vider()
    a, b, c = lire(a), lire(b), lire(c)
    assert a["etat"] == "terminee" and a["debut"] and a["fin"] and a["empreinte_corpus"]
    assert a["mesures"][0]["valeur"] == b["mesures"][0]["valeur"] != c["mesures"][0]["valeur"]
    assert a["mesures"][0]["convention"] == a["parametres"]["convention"]
    assert a["resultats"][0]["donnees"]["series"] == [{"nom": "s", "y": [2]}]
    assert len(client.get("/api/pistes/bonne").json()["executions"]) == 3
    lignes = client.get("/api/mesures/m").json()
    assert [ligne["derniere"] for ligne in lignes] == [True, False, False]


@pytest.mark.parametrize(
    ("corps", "message"),
    [
        ("raise RuntimeError('cassé')", "cassé"),
        ("return 3", "Sortie"),
        ("import os; os._exit(7)", "code 7"),
        ("return Sortie(mesures=[Mesure('m', 1, convention='x')])", "convention inconnue"),
    ],
)
def test_echec_garde_en_historique(ecrire_piste, corps, message):
    ecrire_piste("mauvaise", corps)
    charger("mauvaise")
    id_ = lancer("mauvaise")
    vider()
    e = lire(id_)
    assert e["etat"] == "erreur" and message in e["erreur"]
    assert e["mesures"] == [] and e["resultats"] == []


def test_piste_illisible_ne_bloque_pas_les_autres(ecrire_piste):
    ecrire_piste("ok", BONNE)
    (base.DOSSIER_PISTES / "illisible.py").write_text("def", encoding="utf-8")
    assert list(charger("illisible", "ok")) == ["illisible"]
    assert client.get("/api/pistes/ok").status_code == 200


def test_parametres_controles(ecrire_piste):
    ecrire_piste("reglable", BONNE, "{'n': 3, 'f': 0.5}")
    charger("reglable")
    for mauvais in ({"n": "3"}, {"n": True}, {"z": 1}, {"convention": "x"}):
        r = client.post("/api/pistes/reglable/executions", json={"parametres": mauvais})
        assert r.status_code == 422, mauvais
    e = lire(lancer("reglable", parametres={"f": 1}))
    assert (e["parametres"]["n"], e["parametres"]["f"]) == (3, 1.0)
    vider()


def test_execution_interrompue(ecrire_piste):
    ecrire_piste("bonne", BONNE)
    charger("bonne")
    id_ = lancer("bonne")
    assert worker.prendre() == id_
    assert worker.finir_en_erreur("interrompu") == 1
    assert lire(id_)["erreur"] == "interrompu"


def test_verrou():
    assert not verrou.worker_actif()
    with verrou.tenir():
        assert verrou.worker_actif()
        with pytest.raises(SystemExit), verrou.tenir():
            pass
    assert not verrou.worker_actif()


def test_corpus_api():
    page = client.get("/api/corpus/50", params={"lettres": "ق"}).json()
    assert page["sourate"]["ouverture"] == "ق"
    assert sum(len(v["surlignes"]) for v in page["versets"]) == 57
    assert client.get("/api/corpus/115").status_code == 404
    passages = client.get("/api/passages", params={"texte": "hafs-uthmani", "refs": "1:1,2:1"})
    assert [len(p["mots"]) for p in passages.json()] == [4, 1]
    assert client.get("/api/passages", params={"texte": "x", "refs": "a"}).status_code == 422


def test_pistes_du_depot():
    """Chaque piste livrée va au bout, et les exemples couvrent tous les formats."""
    slugs = []
    for f in (base.RACINE / "pistes").glob("[a-z]*.py"):
        shutil.copy(f, base.DOSSIER_PISTES)
        slugs.append(f.stem)
    assert charger(*slugs) == {}
    ids = [lancer(slug) for slug in slugs]
    vider()
    executions = [lire(i) for i in ids]
    assert [e["erreur"] for e in executions] == [None] * len(ids)
    formats = {r["format"] for e in executions for r in e["resultats"]}
    assert formats == {
        "serie", "distribution", "matrice", "points", "reseau", "tableau", "passages"
    }  # fmt: skip
    with base.ouvrir_session() as s:
        assert s.scalars(select(Execution).where(Execution.etat == "en_attente")).all() == []
