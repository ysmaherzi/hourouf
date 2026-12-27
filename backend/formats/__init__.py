"""What a lead declares and returns.

`Lead`, `Measure`, `Output`, then one `…Data` model per result format and one
function named after the format (`Series`, `Matrix`…) to write it easily.
Everything is validated here, before it reaches the database.
"""

import math
from typing import Annotated, Any, Literal

import numpy as np
import pandas as pd
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, model_validator


def _native(value: Any) -> Any:
    """NumPy and pandas to JSON types; NaN and infinities become null."""
    if isinstance(value, (np.ndarray, pd.Series, pd.Index)):
        value = value.tolist()
    elif isinstance(value, np.generic):
        value = value.item()
    if value is pd.NA or (isinstance(value, float) and not math.isfinite(value)):
        return None
    if isinstance(value, (list, tuple, range)):
        return [_native(v) for v in value]
    if isinstance(value, dict):
        return {k: _native(v) for k, v in value.items()}
    return value


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


Number = float | None
Cell = str | int | float | bool | None


# --- Data, one class per format ---------------------------------------------


class Trace(Model):
    name: str
    y: list[Number]


class SeriesData(Model):
    x: list[str | int | float]
    series: list[Trace] = Field(min_length=1)

    @model_validator(mode="after")
    def _lengths(self):
        for s in self.series:
            if len(s.y) != len(self.x):
                raise ValueError(f'series "{s.name}": {len(s.y)} values for {len(self.x)} x')
        return self


class DistributionData(Model):
    edges: list[float]
    counts: list[int]
    observed: float | None = None

    @model_validator(mode="after")
    def _edges(self):
        if len(self.edges) != len(self.counts) + 1:
            raise ValueError("there must be one more edge than counts")
        return self


class MatrixData(Model):
    rows: list[str]
    columns: list[str]
    values: list[list[Number]]

    @model_validator(mode="after")
    def _size(self):
        if len(self.values) != len(self.rows) or any(
            len(v) != len(self.columns) for v in self.values
        ):
            raise ValueError("the size of values does not match rows and columns")
        return self


class Point(Model):
    x: float
    y: float
    label: str = ""
    group: str = ""


class PointsData(Model):
    points: list[Point]


class Node(Model):
    id: str
    weight: float = 1
    group: str = ""


class Link(Model):
    source: str
    target: str
    weight: float = 1


class NetworkData(Model):
    nodes: list[Node]
    links: list[Link]

    @model_validator(mode="after")
    def _ends(self):
        ids = {n.id for n in self.nodes}
        for link in self.links:
            if not {link.source, link.target} <= ids:
                raise ValueError(f"link to an unknown node: {link.source} – {link.target}")
        return self


class TableData(Model):
    columns: list[str]
    rows: list[list[Cell]]

    @model_validator(mode="after")
    def _width(self):
        if any(len(row) != len(self.columns) for row in self.rows):
            raise ValueError("each row must have as many cells as there are columns")
        return self


class Passage(Model):
    text: str  # text code, e.g. hafs-uthmani
    surah: int
    verse: int
    words: list[int] = []  # positions of the words to highlight, from 1


class PassagesData(Model):
    passages: list[Passage]


class FoundLink(Model):
    """A group of surahs tied to a property of the text. See backend/explore."""

    group: str
    group_label: str
    surahs: list[int]
    feature: str
    feature_label: str
    family: str
    score: float
    p_value: float  # this test alone
    p_corrected: float  # after the whole search


class LinksData(Model):
    links: list[FoundLink]


ChartType = Literal[
    "bars",
    "line",
    "radar",
    "histogram",
    "heatmap",
    "scatter",
    "network",
    "table",
    "passages",
    "links",
    "area",
    "step",
    "boxplot",
    "cumulative",
    "ranking",
    "parallel",
    "bubble",
    "density",
    "pairs",
    "chord",
]

# The first type is used when the lead does not choose one. The site hides those that do not
# suit the data (see frontend/src/charts/build.ts).
# fmt: off
POSSIBLE_CHARTS: dict[str, tuple[str, ...]] = {
    "series": (
        "bars", "line", "radar", "area", "step", "scatter", "heatmap", "boxplot", "cumulative",
        "ranking",
    ),
    "distribution": ("histogram", "area", "cumulative"),
    "matrix": (
        "heatmap", "bars", "line", "radar", "bubble", "parallel", "boxplot", "cumulative",
        "ranking",
    ),
    "points": ("scatter", "density", "boxplot", "cumulative", "ranking"),
    "network": ("network", "chord", "heatmap", "bubble", "ranking"),
    "table": ("table", "pairs", "parallel", "boxplot", "ranking"),
    "passages": ("passages", "bars", "ranking"),
    "links": (
        "links", "scatter", "density", "heatmap", "bubble", "boxplot", "cumulative", "ranking",
    ),
}
# fmt: on


# --- Charts ------------------------------------------------------------------


class ChartOptions(Model):
    x_label: str | None = None
    y_label: str | None = None
    unit: str | None = None
    stacked: bool = False
    midpoint: float | None = None  # heatmap: neutral value, with one hue on each side


class Chart(Model):
    type: ChartType
    title: str
    options: ChartOptions = ChartOptions()


def _chart(type_: str):
    def factory(title: str, **options: Any) -> Chart:
        return Chart(type=type_, title=title, options=ChartOptions(**options))

    return factory


Bars = _chart("bars")
Line = _chart("line")
Radar = _chart("radar")
Histogram = _chart("histogram")
Heatmap = _chart("heatmap")
Scatter = _chart("scatter")
NetworkGraph = _chart("network")
TableView = _chart("table")
PassagesView = _chart("passages")
LinksView = _chart("links")
Area = _chart("area")
Step = _chart("step")
Boxplot = _chart("boxplot")
Cumulative = _chart("cumulative")
Ranking = _chart("ranking")
Parallel = _chart("parallel")
Bubble = _chart("bubble")
Density = _chart("density")
Pairs = _chart("pairs")
Chord = _chart("chord")


# --- Results -----------------------------------------------------------------


class _Result(Model):
    name: str
    charts: list[Chart] = []

    @model_validator(mode="after")
    def _charts(self):
        possible = POSSIBLE_CHARTS[self.format]
        if not self.charts:
            self.charts = [Chart(type=possible[0], title=self.name)]
        for c in self.charts:
            if c.type not in possible:
                raise ValueError(f'"{c.type}" cannot display the "{self.format}" format')
        return self


class SeriesResult(_Result):
    format: Literal["series"] = "series"
    data: SeriesData


class DistributionResult(_Result):
    format: Literal["distribution"] = "distribution"
    data: DistributionData


class MatrixResult(_Result):
    format: Literal["matrix"] = "matrix"
    data: MatrixData


class PointsResult(_Result):
    format: Literal["points"] = "points"
    data: PointsData


class NetworkResult(_Result):
    format: Literal["network"] = "network"
    data: NetworkData


class TableResult(_Result):
    format: Literal["table"] = "table"
    data: TableData


class PassagesResult(_Result):
    format: Literal["passages"] = "passages"
    data: PassagesData


class LinksResult(_Result):
    format: Literal["links"] = "links"
    data: LinksData


Result = Annotated[
    SeriesResult
    | DistributionResult
    | MatrixResult
    | PointsResult
    | NetworkResult
    | TableResult
    | PassagesResult
    | LinksResult,
    Field(discriminator="format"),
]

Charts = list[Chart] | None


def Series(name: str, *, x, y=None, series: dict | None = None, charts: Charts = None):
    """One series (`y`) or several (`series={"name": values}`) on the same x axis."""
    if (y is None) == (series is None):
        raise ValueError("give either y or series")
    traces = series if series is not None else {name: y}
    data = {
        "x": _native(x),
        "series": [{"name": n, "y": _native(v)} for n, v in traces.items()],
    }
    return SeriesResult(name=name, data=data, charts=charts or [])


def Distribution(name: str, *, draws, observed=None, bins=50, charts: Charts = None):
    """Aggregates the draws into a histogram: only the counts are stored."""
    counts, edges = np.histogram(np.asarray(draws, dtype=float), bins=bins)
    data = {"edges": _native(edges), "counts": _native(counts), "observed": _native(observed)}
    return DistributionResult(name=name, data=data, charts=charts or [])


def Matrix(name: str, *, rows, columns, values, charts: Charts = None):
    data = {
        "rows": [str(v) for v in rows],
        "columns": [str(v) for v in columns],
        "values": _native(np.asarray(values, dtype=float)),
    }
    return MatrixResult(name=name, data=data, charts=charts or [])


def Points(name: str, *, points: list[dict], charts: Charts = None):
    return PointsResult(name=name, data={"points": _native(points)}, charts=charts or [])


def Network(name: str, *, nodes: list[dict], links: list[dict], charts: Charts = None):
    data = {"nodes": _native(nodes), "links": _native(links)}
    return NetworkResult(name=name, data=data, charts=charts or [])


def Table(name: str, *, columns, rows, charts: Charts = None):
    data = {"columns": list(columns), "rows": _native(list(rows))}
    return TableResult(name=name, data=data, charts=charts or [])


def Passages(name: str, *, passages: list[dict], charts: Charts = None):
    return PassagesResult(name=name, data={"passages": _native(passages)}, charts=charts or [])


def Links(name: str, *, links: list[dict], charts: Charts = None):
    return LinksResult(name=name, data={"links": _native(links)}, charts=charts or [])


# --- Lead and output ---------------------------------------------------------


class Lead(Model):
    title: str
    hypothesis: str
    family: str
    origin: Literal["claude", "literature", "user"]
    status: Literal["proposed", "kept", "rejected"] = "proposed"
    conclusion: str | None = None
    # Parameters that can be changed before launching, with their default value.
    parameters: dict[str, str | int | float | bool] = {}

    @model_validator(mode="after")
    def _reserved(self):
        if "convention" in self.parameters:
            raise ValueError('"convention" is a parameter shared by all leads')
        return self


class Measure(Model):
    name: str
    value: Annotated[float, BeforeValidator(_native)]
    unit: str | None = None
    convention: str | None = None  # code; defaults to the convention of the run

    def __init__(self, name: str, value: Any, unit: str | None = None, **rest: Any):
        super().__init__(name=name, value=value, unit=unit, **rest)


class Output(Model):
    measures: list[Measure] = []
    results: list[Result] = []

    @model_validator(mode="after")
    def _unique_names(self):
        keys = [(m.name, m.convention) for m in self.measures]
        if len(keys) != len(set(keys)):
            raise ValueError("two measures have the same name and the same convention")
        return self
