"""API responses. The TypeScript types of the site are generated from them (`make types`)."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from backend import formats
from backend.corpus.letters import Rules

State = Literal["pending", "running", "done", "error"]
Status = Literal["proposed", "kept", "rejected"]
Parameters = dict[str, str | int | float | bool]


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class RunSummary(Out):
    id: int
    state: State
    parameters: Parameters
    seed: int | None
    git_commit: str | None
    corpus_fingerprint: str | None
    requested_at: str
    started_at: str | None
    finished_at: str | None
    error: str | None


class MeasureOut(BaseModel):
    name: str
    value: float
    unit: str | None
    convention: str | None


class LeadSummary(Out):
    slug: str
    title: str
    family: str
    origin: str
    status: Status
    created_at: str
    latest: RunSummary | None
    measures: list[MeasureOut]  # from the latest completed run


class LeadDetail(Out):
    slug: str
    title: str
    hypothesis: str
    family: str
    origin: str
    status: Status
    conclusion: str | None
    parameters: Parameters
    created_at: str
    runs: list[RunSummary]


class ChartOut(BaseModel):
    id: int
    type: formats.ChartType
    title: str
    options: formats.ChartOptions


class _ResultOut(BaseModel):
    id: int
    name: str
    charts: list[ChartOut]
    possible_types: list[formats.ChartType]


class SeriesOut(_ResultOut):
    format: Literal["series"]
    data: formats.SeriesData


class DistributionOut(_ResultOut):
    format: Literal["distribution"]
    data: formats.DistributionData


class MatrixOut(_ResultOut):
    format: Literal["matrix"]
    data: formats.MatrixData


class PointsOut(_ResultOut):
    format: Literal["points"]
    data: formats.PointsData


class NetworkOut(_ResultOut):
    format: Literal["network"]
    data: formats.NetworkData


class TableOut(_ResultOut):
    format: Literal["table"]
    data: formats.TableData


class PassagesOut(_ResultOut):
    format: Literal["passages"]
    data: formats.PassagesData


class LinksOut(_ResultOut):
    format: Literal["links"]
    data: formats.LinksData


ResultOut = Annotated[
    SeriesOut
    | DistributionOut
    | MatrixOut
    | PointsOut
    | NetworkOut
    | TableOut
    | PassagesOut
    | LinksOut,
    Field(discriminator="format"),
]


class RunDetail(RunSummary):
    measures: list[MeasureOut]
    results: list[ResultOut]


class RunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    parameters: Parameters = {}
    seed: int | None = Field(default=None, ge=0)


class FeatureOut(BaseModel):
    slug: str
    title: str
    rationale: str = ""
    family: str = ""
    origin: str = ""
    error: str | None = None


class ProposalOut(BaseModel):
    slug: str
    code: str


class ProposalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    count: int = Field(default=3, ge=1, le=6)


class ProposalDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    accept: bool


class ComparisonRow(BaseModel):
    slug: str
    title: str
    run_id: int
    latest: bool  # latest completed run of the lead
    finished_at: str | None
    parameters: Parameters
    convention: str | None
    value: float
    unit: str | None


class ConventionOut(Out):
    code: str
    text: str
    rules: Rules


class SurahOut(Out):
    number: int
    name_ar: str
    name_fr: str
    period: Literal["meccan", "medinan"]
    revelation_order: int
    opening: str | None


class VerseOut(BaseModel):
    surah: int
    number: int
    content: str
    basmala: str | None
    highlights: list[int]  # positions, in content, of the signs to highlight
    basmala_highlights: list[int]


class LetterCountOut(BaseModel):
    letter: str
    n: int
    n_opening: int


class SurahPage(BaseModel):
    surah: SurahOut
    convention: str
    source: str
    source_url: str
    license: str
    verses: list[VerseOut]
    counts: list[LetterCountOut]


class WordOut(BaseModel):
    position: int
    form: str


class PassageOut(BaseModel):
    text: str
    surah: int
    verse: int
    words: list[WordOut]


class ImageOut(BaseModel):
    file: str  # path under /api/images/files/
    type: formats.ChartType
    title: str


class DrawnRun(BaseModel):
    slug: str
    title: str
    run_id: int
    finished_at: str | None
    parameters: Parameters
    images: list[ImageOut]


class Gallery(BaseModel):
    version: int  # changes when the images are drawn again: a file keeps its name
    runs: list[DrawnRun]


class ToolStatus(BaseModel):
    worker_active: bool
    pending: int
    running: int
