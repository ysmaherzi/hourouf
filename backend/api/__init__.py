"""Site API: `uvicorn backend.api:app`. It reads the database and queues computation requests."""

import json
import re
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, select, tuple_
from sqlalchemy.orm import Session, selectinload

from backend import db
from backend.api import schemas as S
from backend.corpus import letters as L
from backend.corpus.access import DEFAULT_CONVENTION
from backend.explore import proposals
from backend.explore.features import feature_files, load_feature
from backend.formats import POSSIBLE_CHARTS
from backend.models import (
    Convention,
    Lead,
    LetterCount,
    Measure,
    Opening,
    Result,
    Run,
    Surah,
    Text,
    Verse,
    Word,
)
from backend.queue import InvalidRequest, enqueue
from backend.worker import lock

app = FastAPI(title="Hourouf", generate_unique_id_function=lambda route: route.name)


def _session():
    with db.open_session() as session:
        yield session


Db = Annotated[Session, Depends(_session)]


def _measure(m: Measure) -> S.MeasureOut:
    return S.MeasureOut(
        name=m.name,
        value=m.value,
        unit=m.unit,
        convention=m.convention.code if m.convention else None,
    )


def _lead(session: Session, slug: str) -> Lead:
    lead = session.scalar(select(Lead).where(Lead.slug == slug))
    if lead is None:
        raise HTTPException(404, f"Piste inconnue : {slug}")
    return lead


def _latest(session: Session, *conditions) -> list[int]:
    """Id of the latest run of each lead."""
    return list(session.scalars(select(func.max(Run.id)).where(*conditions).group_by(Run.lead_id)))


# --- Leads and runs ----------------------------------------------------------


@app.get("/api/status")
def read_status(session: Db) -> S.ToolStatus:
    n = dict(session.execute(select(Run.state, func.count()).group_by(Run.state)).all())
    return S.ToolStatus(
        worker_active=lock.worker_active(),
        pending=n.get("pending", 0),
        running=n.get("running", 0),
    )


@app.get("/api/leads")
def list_leads(session: Db) -> list[S.LeadSummary]:
    latest = {
        r.lead_id: r for r in session.scalars(select(Run).where(Run.id.in_(_latest(session))))
    }
    done = {
        r.lead_id: r
        for r in session.scalars(
            select(Run)
            .where(Run.id.in_(_latest(session, Run.state == "done")))
            .options(selectinload(Run.measures).selectinload(Measure.convention))
        )
    }
    return [
        S.LeadSummary(
            slug=lead.slug,
            title=lead.title,
            family=lead.family,
            origin=lead.origin,
            status=lead.status,
            created_at=lead.created_at,
            latest=latest.get(lead.id),
            measures=[_measure(m) for m in done[lead.id].measures] if lead.id in done else [],
        )
        for lead in session.scalars(select(Lead).order_by(Lead.title))
    ]


@app.get("/api/leads/{slug}")
def read_lead(slug: str, session: Db) -> S.LeadDetail:
    lead = _lead(session, slug)
    runs = session.scalars(select(Run).where(Run.lead_id == lead.id).order_by(Run.id.desc())).all()
    fields = {f: getattr(lead, f) for f in S.LeadDetail.model_fields if f != "runs"}
    return S.LeadDetail(**fields, runs=runs)


@app.post("/api/leads/{slug}/runs", status_code=201)
def launch_lead(slug: str, request: S.RunRequest, session: Db) -> S.RunSummary:
    try:
        run = enqueue(session, _lead(session, slug), request.parameters, request.seed)
    except InvalidRequest as e:
        raise HTTPException(422, str(e)) from e
    session.commit()
    return S.RunSummary.model_validate(run)


@app.get("/api/runs/{run_id}")
def read_run(run_id: int, session: Db) -> S.RunDetail:
    run = session.scalar(
        select(Run)
        .where(Run.id == run_id)
        .options(
            selectinload(Run.measures).selectinload(Measure.convention),
            selectinload(Run.results).selectinload(Result.charts),
        )
    )
    if run is None:
        raise HTTPException(404, f"Exécution inconnue : {run_id}")
    return S.RunDetail(
        **S.RunSummary.model_validate(run).model_dump(),
        measures=[_measure(m) for m in run.measures],
        results=[
            {
                "id": r.id,
                "name": r.name,
                "format": r.format,
                "data": r.data,
                "possible_types": POSSIBLE_CHARTS[r.format],
                "charts": [
                    {"id": c.id, "type": c.type, "title": c.title, "options": c.options}
                    for c in r.charts
                ],
            }
            for r in run.results
        ],
    )


# --- Exploration -------------------------------------------------------------


@app.get("/api/features")
def list_features() -> list[S.FeatureOut]:
    found = []
    for slug in (f.stem for f in feature_files()):
        try:
            d = load_feature(slug).declared
        except Exception as e:  # noqa: BLE001 — arbitrary feature code
            found.append(S.FeatureOut(slug=slug, title=slug, error=str(e)))
        else:
            found.append(
                S.FeatureOut(
                    slug=slug,
                    title=d.title,
                    rationale=d.rationale,
                    family=d.family,
                    origin=d.origin,
                )
            )
    return found


@app.get("/api/proposals")
def list_proposals() -> list[S.ProposalOut]:
    return [S.ProposalOut(slug=slug, code=code) for slug, code in proposals.list_proposals()]


@app.post("/api/proposals", status_code=201)
def ask_proposals(request: S.ProposalRequest) -> list[str]:
    try:
        return proposals.propose(request.count)
    except proposals.ProposalError as e:
        raise HTTPException(502, str(e)) from e


@app.post("/api/proposals/{slug}")
def decide_proposal(slug: str, decision: S.ProposalDecision) -> list[S.ProposalOut]:
    try:
        proposals.decide(slug, decision.accept)
    except FileNotFoundError as e:
        raise HTTPException(404, f"Proposition inconnue : {slug}") from e
    except FileExistsError as e:
        raise HTTPException(409, f"Un fichier {slug}.py existe déjà") from e
    return list_proposals()


# --- Comparison --------------------------------------------------------------


@app.get("/api/measures")
def list_measure_names(session: Db) -> list[str]:
    return list(session.scalars(select(Measure.name).distinct().order_by(Measure.name)))


@app.get("/api/measures/{name}")
def compare_measure(name: str, session: Db) -> list[S.ComparisonRow]:
    latest = set(_latest(session, Run.state == "done"))
    rows = session.execute(
        select(Measure, Run, Lead, Convention.code)
        .join(Run, Measure.run_id == Run.id)
        .join(Lead, Run.lead_id == Lead.id)
        .outerjoin(Convention, Measure.convention_id == Convention.id)
        .where(Measure.name == name)
        .order_by(Lead.title, Run.id.desc(), Measure.id)
    )
    return [
        S.ComparisonRow(
            slug=lead.slug,
            title=lead.title,
            run_id=run.id,
            latest=run.id in latest,
            finished_at=run.finished_at,
            parameters=run.parameters,
            convention=code,
            value=m.value,
            unit=m.unit,
        )
        for m, run, lead, code in rows
    ]


# --- Images of the charts, drawn by `make images` ------------------------------

app.mount("/api/images/files", StaticFiles(directory=db.GRAPHS_DIR, check_dir=False))


@app.get("/api/images")
def list_images() -> S.Gallery:
    index = db.GRAPHS_DIR / "images.json"
    try:
        return S.Gallery(
            version=index.stat().st_mtime_ns // 1_000_000,
            runs=json.loads(index.read_text(encoding="utf-8")),
        )
    except FileNotFoundError:  # never drawn, or being drawn again
        return S.Gallery(version=0, runs=[])


# --- Corpus ------------------------------------------------------------------


@app.get("/api/conventions")
def list_conventions(session: Db) -> list[S.ConventionOut]:
    return [
        S.ConventionOut(code=c.code, text=text, rules=L.Rules(**c.rules))
        for c, text in session.execute(
            select(Convention, Text.code).join(Text).order_by(Convention.id)
        )
    ]


def _surahs(session: Session, *conditions) -> list[S.SurahOut]:
    openings: dict[int, str] = {}
    for o in session.scalars(select(Opening).order_by(Opening.surah, Opening.position)):
        openings[o.surah] = openings.get(o.surah, "") + o.letter
    return [
        S.SurahOut(
            number=s.number,
            name_ar=s.name_ar,
            name_fr=s.name_fr,
            period=s.period,
            revelation_order=s.revelation_order,
            opening=openings.get(s.number),
        )
        for s in session.scalars(select(Surah).where(*conditions).order_by(Surah.number))
    ]


@app.get("/api/surahs")
def list_surahs(session: Db) -> list[S.SurahOut]:
    return _surahs(session)


@app.get("/api/corpus/{surah}")
def read_surah(
    surah: int, session: Db, convention: str = DEFAULT_CONVENTION, letters: str = ""
) -> S.SurahPage:
    found = _surahs(session, Surah.number == surah)
    chosen = session.scalar(select(Convention).where(Convention.code == convention))
    if not found or chosen is None:
        raise HTTPException(404, "Sourate ou convention inconnue")
    table = L.Rules(**chosen.rules).table()
    source = chosen.text.source
    return S.SurahPage(
        surah=found[0],
        convention=convention,
        source=source.name,
        source_url=source.url,
        license=source.license,
        verses=[
            S.VerseOut(
                surah=v.surah,
                number=v.number,
                content=v.content,
                basmala=v.basmala,
                highlights=L.indices(v.content, letters, table),
                basmala_highlights=(
                    L.indices(v.basmala, letters, table)
                    if v.basmala and chosen.rules["basmala"]
                    else []
                ),
            )
            for v in session.scalars(
                select(Verse)
                .where(Verse.text_id == chosen.text_id, Verse.surah == surah)
                .order_by(Verse.number)
            )
        ],
        counts=[
            S.LetterCountOut(letter=c.letter, n=c.n, n_opening=c.n_opening)
            for c in session.scalars(
                select(LetterCount)
                .where(LetterCount.convention_id == chosen.id, LetterCount.surah == surah)
                .order_by(LetterCount.n.desc())
            )
        ],
    )


@app.get("/api/passages")
def read_passages(
    session: Db, text: str, refs: Annotated[str, Query(description="e.g. 2:1,50:3")]
) -> list[S.PassageOut]:
    if not re.fullmatch(r"\d{1,3}:\d{1,3}(,\d{1,3}:\d{1,3})*", refs):
        raise HTTPException(422, "refs attend une liste de sourate:verset")
    keys = [tuple(map(int, ref.split(":"))) for ref in refs.split(",")]
    rows = session.execute(
        select(Verse.surah, Verse.number, Word.position, Word.form)
        .join(Word, Word.verse_id == Verse.id)
        .join(Text, Verse.text_id == Text.id)
        .where(Text.code == text, tuple_(Verse.surah, Verse.number).in_(keys))
        .order_by(Verse.surah, Verse.number, Word.position)
    )
    passages: dict[tuple[int, int], S.PassageOut] = {}
    for s, v, position, form in rows:
        passage = passages.setdefault((s, v), S.PassageOut(text=text, surah=s, verse=v, words=[]))
        passage.words.append(S.WordOut(position=position, form=form))
    return list(passages.values())
