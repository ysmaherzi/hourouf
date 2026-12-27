"""Database tables. See the database section of CLAUDE.md."""

from datetime import UTC, datetime

from sqlalchemy import JSON, CheckConstraint, ForeignKey, Index, MetaData, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def now() -> str:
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


# --- Part 1: the corpus -----------------------------------------------------


class Source(Base):
    __tablename__ = "source"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True)
    url: Mapped[str]
    license: Mapped[str]
    sha256: Mapped[str]


class Text(Base):
    __tablename__ = "text"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(unique=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("source.id"))
    source: Mapped[Source] = relationship()


class Surah(Base):
    __tablename__ = "surah"
    number: Mapped[int] = mapped_column(primary_key=True)
    name_ar: Mapped[str]
    name_fr: Mapped[str]
    period: Mapped[str]  # meccan, medinan
    revelation_order: Mapped[int]


class Opening(Base):
    __tablename__ = "opening"
    surah: Mapped[int] = mapped_column(ForeignKey("surah.number"), primary_key=True)
    position: Mapped[int] = mapped_column(primary_key=True)
    letter: Mapped[str] = mapped_column(index=True)


class Verse(Base):
    __tablename__ = "verse"
    __table_args__ = (UniqueConstraint("text_id", "surah", "number"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    text_id: Mapped[int] = mapped_column(ForeignKey("text.id"))
    surah: Mapped[int] = mapped_column(ForeignKey("surah.number"))
    number: Mapped[int]
    content: Mapped[str]
    basmala: Mapped[str | None]


class Word(Base):
    __tablename__ = "word"
    __table_args__ = (UniqueConstraint("verse_id", "position"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    verse_id: Mapped[int] = mapped_column(ForeignKey("verse.id", ondelete="CASCADE"))
    position: Mapped[int]
    form: Mapped[str]
    opening: Mapped[bool] = mapped_column(default=False)  # belongs to the opening letters
    root: Mapped[str | None] = mapped_column(index=True)
    lemma: Mapped[str | None]
    category: Mapped[str | None]


class Convention(Base):
    __tablename__ = "convention"
    id: Mapped[int] = mapped_column(primary_key=True)
    text_id: Mapped[int] = mapped_column(ForeignKey("text.id"))
    code: Mapped[str] = mapped_column(unique=True)
    rules: Mapped[dict] = mapped_column(JSON)
    text: Mapped[Text] = relationship()


class LetterCount(Base):
    __tablename__ = "letter_count"
    convention_id: Mapped[int] = mapped_column(ForeignKey("convention.id"), primary_key=True)
    surah: Mapped[int] = mapped_column(ForeignKey("surah.number"), primary_key=True)
    letter: Mapped[str] = mapped_column(primary_key=True)
    n: Mapped[int]
    n_opening: Mapped[int]  # share of n that comes from the opening letters


# --- Part 2: leads and their results ----------------------------------------


class Lead(Base):
    __tablename__ = "lead"
    __table_args__ = (
        CheckConstraint("status IN ('proposed', 'kept', 'rejected')", name="status"),
        CheckConstraint("json_valid(parameters)", name="parameters"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(unique=True)
    title: Mapped[str]
    hypothesis: Mapped[str]
    family: Mapped[str]
    origin: Mapped[str]
    status: Mapped[str] = mapped_column(default="proposed", server_default="proposed")
    conclusion: Mapped[str | None]
    parameters: Mapped[dict] = mapped_column(JSON, default=dict, server_default="{}")
    created_at: Mapped[str] = mapped_column(default=now)


class Run(Base):
    __tablename__ = "run"
    __table_args__ = (
        CheckConstraint("state IN ('pending', 'running', 'done', 'error')", name="state"),
        CheckConstraint("json_valid(parameters)", name="parameters"),
        Index(None, "lead_id"),
        Index(None, "state"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    lead_id: Mapped[int] = mapped_column(ForeignKey("lead.id"))
    state: Mapped[str] = mapped_column(default="pending", server_default="pending")
    parameters: Mapped[dict] = mapped_column(JSON, default=dict, server_default="{}")
    seed: Mapped[int | None]
    git_commit: Mapped[str | None]
    corpus_fingerprint: Mapped[str | None]
    requested_at: Mapped[str] = mapped_column(default=now)
    started_at: Mapped[str | None]
    finished_at: Mapped[str | None]
    error: Mapped[str | None]

    lead: Mapped[Lead] = relationship()
    measures: Mapped[list["Measure"]] = relationship(order_by="Measure.id")
    results: Mapped[list["Result"]] = relationship(order_by="Result.id")


class Measure(Base):
    __tablename__ = "measure"
    __table_args__ = (Index(None, "run_id"), Index(None, "name"))
    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("run.id", ondelete="CASCADE"))
    convention_id: Mapped[int | None] = mapped_column(ForeignKey("convention.id"))
    name: Mapped[str]
    value: Mapped[float]
    unit: Mapped[str | None]
    convention: Mapped[Convention | None] = relationship()


class Result(Base):
    __tablename__ = "result"
    __table_args__ = (
        CheckConstraint("json_valid(data)", name="data"),
        Index(None, "run_id"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("run.id", ondelete="CASCADE"))
    name: Mapped[str]
    format: Mapped[str]
    data: Mapped[dict] = mapped_column(JSON)
    charts: Mapped[list["Chart"]] = relationship(order_by="Chart.rank")


class Chart(Base):
    __tablename__ = "chart"
    __table_args__ = (
        CheckConstraint("json_valid(options)", name="options"),
        Index(None, "result_id"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    result_id: Mapped[int] = mapped_column(ForeignKey("result.id", ondelete="CASCADE"))
    type: Mapped[str]
    title: Mapped[str]
    options: Mapped[dict] = mapped_column(JSON, default=dict, server_default="{}")
    rank: Mapped[int] = mapped_column(default=0, server_default="0")
