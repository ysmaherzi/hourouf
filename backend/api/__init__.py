"""API du site : `uvicorn backend.api:app`. Elle lit la base et y dépose des demandes de calcul."""

import re
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from sqlalchemy import func, select, tuple_
from sqlalchemy.orm import Session, selectinload

from backend import base
from backend.api import schemas as S
from backend.corpus import lettres as L
from backend.corpus.acces import CONVENTION_DEFAUT
from backend.demandes import DemandeInvalide, demander
from backend.formats import GRAPHES_POSSIBLES
from backend.modeles import (
    CompteLettre,
    Convention,
    Execution,
    Mesure,
    Mot,
    Ouverture,
    Piste,
    Resultat,
    Sourate,
    Texte,
    Verset,
)
from backend.worker import verrou

app = FastAPI(title="Hourouf", generate_unique_id_function=lambda route: route.name)


def _session():
    with base.ouvrir_session() as session:
        yield session


Base = Annotated[Session, Depends(_session)]


def _mesure(m: Mesure) -> S.MesureLue:
    return S.MesureLue(
        nom=m.nom,
        valeur=m.valeur,
        unite=m.unite,
        convention=m.convention.code if m.convention else None,
    )


def _piste(session: Session, slug: str) -> Piste:
    piste = session.scalar(select(Piste).where(Piste.slug == slug))
    if piste is None:
        raise HTTPException(404, f"Piste inconnue : {slug}")
    return piste


def _dernieres(session: Session, *conditions) -> list[int]:
    """Id de la dernière exécution de chaque piste."""
    return list(
        session.scalars(
            select(func.max(Execution.id)).where(*conditions).group_by(Execution.piste_id)
        )
    )


# --- Pistes et exécutions ----------------------------------------------------


@app.get("/api/etat")
def lire_etat(session: Base) -> S.EtatOutil:
    n = dict(session.execute(select(Execution.etat, func.count()).group_by(Execution.etat)).all())
    return S.EtatOutil(
        worker_actif=verrou.worker_actif(),
        en_attente=n.get("en_attente", 0),
        en_cours=n.get("en_cours", 0),
    )


@app.get("/api/pistes")
def lister_pistes(session: Base) -> list[S.PisteResume]:
    dernieres = {
        e.piste_id: e
        for e in session.scalars(select(Execution).where(Execution.id.in_(_dernieres(session))))
    }
    terminees = {
        e.piste_id: e
        for e in session.scalars(
            select(Execution)
            .where(Execution.id.in_(_dernieres(session, Execution.etat == "terminee")))
            .options(selectinload(Execution.mesures).selectinload(Mesure.convention))
        )
    }
    return [
        S.PisteResume(
            slug=p.slug,
            titre=p.titre,
            famille=p.famille,
            origine=p.origine,
            statut=p.statut,
            cree_le=p.cree_le,
            derniere=dernieres.get(p.id),
            mesures=[_mesure(m) for m in terminees[p.id].mesures] if p.id in terminees else [],
        )
        for p in session.scalars(select(Piste).order_by(Piste.titre))
    ]


@app.get("/api/pistes/{slug}")
def lire_piste(slug: str, session: Base) -> S.PisteDetail:
    piste = _piste(session, slug)
    executions = session.scalars(
        select(Execution).where(Execution.piste_id == piste.id).order_by(Execution.id.desc())
    ).all()
    champs = {c: getattr(piste, c) for c in S.PisteDetail.model_fields if c != "executions"}
    return S.PisteDetail(**champs, executions=executions)


@app.post("/api/pistes/{slug}/executions", status_code=201)
def lancer_piste(slug: str, demande: S.Demande, session: Base) -> S.ExecutionResume:
    try:
        execution = demander(session, _piste(session, slug), demande.parametres, demande.graine)
    except DemandeInvalide as e:
        raise HTTPException(422, str(e)) from e
    session.commit()
    return S.ExecutionResume.model_validate(execution)


@app.get("/api/executions/{execution_id}")
def lire_execution(execution_id: int, session: Base) -> S.ExecutionDetail:
    execution = session.scalar(
        select(Execution)
        .where(Execution.id == execution_id)
        .options(
            selectinload(Execution.mesures).selectinload(Mesure.convention),
            selectinload(Execution.resultats).selectinload(Resultat.graphiques),
        )
    )
    if execution is None:
        raise HTTPException(404, f"Exécution inconnue : {execution_id}")
    return S.ExecutionDetail(
        **S.ExecutionResume.model_validate(execution).model_dump(),
        mesures=[_mesure(m) for m in execution.mesures],
        resultats=[
            {
                "id": r.id,
                "nom": r.nom,
                "format": r.format,
                "donnees": r.donnees,
                "types_possibles": GRAPHES_POSSIBLES[r.format],
                "graphiques": [
                    {"id": g.id, "type": g.type, "titre": g.titre, "options": g.options}
                    for g in r.graphiques
                ],
            }
            for r in execution.resultats
        ],
    )


# --- Comparaison -------------------------------------------------------------


@app.get("/api/mesures")
def lister_noms_mesures(session: Base) -> list[str]:
    return list(session.scalars(select(Mesure.nom).distinct().order_by(Mesure.nom)))


@app.get("/api/mesures/{nom}")
def comparer_mesure(nom: str, session: Base) -> list[S.LigneComparaison]:
    dernieres = set(_dernieres(session, Execution.etat == "terminee"))
    lignes = session.execute(
        select(Mesure, Execution, Piste, Convention.code)
        .join(Execution, Mesure.execution_id == Execution.id)
        .join(Piste, Execution.piste_id == Piste.id)
        .outerjoin(Convention, Mesure.convention_id == Convention.id)
        .where(Mesure.nom == nom)
        .order_by(Piste.titre, Execution.id.desc(), Mesure.id)
    )
    return [
        S.LigneComparaison(
            slug=p.slug,
            titre=p.titre,
            execution_id=e.id,
            derniere=e.id in dernieres,
            fin=e.fin,
            parametres=e.parametres,
            convention=code,
            valeur=m.valeur,
            unite=m.unite,
        )
        for m, e, p, code in lignes
    ]


# --- Corpus ------------------------------------------------------------------


@app.get("/api/conventions")
def lister_conventions(session: Base) -> list[S.ConventionLue]:
    return [
        S.ConventionLue(code=c.code, texte=texte, regles=L.Regles(**c.regles))
        for c, texte in session.execute(
            select(Convention, Texte.code).join(Texte).order_by(Convention.id)
        )
    ]


def _sourates(session: Session, *conditions) -> list[S.SourateLue]:
    ouvertures: dict[int, str] = {}
    for o in session.scalars(select(Ouverture).order_by(Ouverture.sourate, Ouverture.position)):
        ouvertures[o.sourate] = ouvertures.get(o.sourate, "") + o.lettre
    return [
        S.SourateLue(
            numero=s.numero,
            nom_ar=s.nom_ar,
            nom_fr=s.nom_fr,
            periode=s.periode,
            ordre_revelation=s.ordre_revelation,
            ouverture=ouvertures.get(s.numero),
        )
        for s in session.scalars(select(Sourate).where(*conditions).order_by(Sourate.numero))
    ]


@app.get("/api/sourates")
def lister_sourates(session: Base) -> list[S.SourateLue]:
    return _sourates(session)


@app.get("/api/corpus/{sourate}")
def lire_sourate(
    sourate: int, session: Base, convention: str = CONVENTION_DEFAUT, lettres: str = ""
) -> S.PageSourate:
    trouvees = _sourates(session, Sourate.numero == sourate)
    choisie = session.scalar(select(Convention).where(Convention.code == convention))
    if not trouvees or choisie is None:
        raise HTTPException(404, "Sourate ou convention inconnue")
    table = L.Regles(**choisie.regles).table()
    source = choisie.texte.source
    return S.PageSourate(
        sourate=trouvees[0],
        convention=convention,
        source=source.nom,
        source_url=source.url,
        licence=source.licence,
        versets=[
            S.VersetLu(
                sourate=v.sourate,
                numero=v.numero,
                contenu=v.contenu,
                basmala=v.basmala,
                surlignes=L.indices(v.contenu, lettres, table),
                surlignes_basmala=(
                    L.indices(v.basmala, lettres, table)
                    if v.basmala and choisie.regles["basmala"]
                    else []
                ),
            )
            for v in session.scalars(
                select(Verset)
                .where(Verset.texte_id == choisie.texte_id, Verset.sourate == sourate)
                .order_by(Verset.numero)
            )
        ],
        comptes=[
            S.CompteLu(lettre=c.lettre, n=c.n, n_ouverture=c.n_ouverture)
            for c in session.scalars(
                select(CompteLettre)
                .where(CompteLettre.convention_id == choisie.id, CompteLettre.sourate == sourate)
                .order_by(CompteLettre.n.desc())
            )
        ],
    )


@app.get("/api/passages")
def lire_passages(
    session: Base, texte: str, refs: Annotated[str, Query(description="ex. 2:1,50:3")]
) -> list[S.PassageLu]:
    if not re.fullmatch(r"\d{1,3}:\d{1,3}(,\d{1,3}:\d{1,3})*", refs):
        raise HTTPException(422, "refs attend une liste de sourate:verset")
    cles = [tuple(map(int, ref.split(":"))) for ref in refs.split(",")]
    lignes = session.execute(
        select(Verset.sourate, Verset.numero, Mot.position, Mot.forme)
        .join(Mot, Mot.verset_id == Verset.id)
        .join(Texte, Verset.texte_id == Texte.id)
        .where(Texte.code == texte, tuple_(Verset.sourate, Verset.numero).in_(cles))
        .order_by(Verset.sourate, Verset.numero, Mot.position)
    )
    passages: dict[tuple[int, int], S.PassageLu] = {}
    for s, v, position, forme in lignes:
        passage = passages.setdefault(
            (s, v), S.PassageLu(texte=texte, sourate=s, verset=v, mots=[])
        )
        passage.mots.append(S.MotLu(position=position, forme=forme))
    return list(passages.values())
