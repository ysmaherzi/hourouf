import numpy as np
import pytest
from pydantic import ValidationError

from backend.formats import Distribution, Heatmap, Matrix, Measure, Network, Output, Series, Table


def test_numpy_and_nan():
    r = Series("a", x=np.arange(3), y=np.array([1.5, np.nan, np.inf]))
    assert r.data.x == [0, 1, 2]
    assert r.data.series[0].y == [1.5, None, None]
    assert r.charts[0].type == "bars"


def test_distribution_is_aggregated():
    d = Distribution("a", draws=np.zeros(1000), observed=2).data
    assert len(d.counts) == 50
    assert sum(d.counts) == 1000


@pytest.mark.parametrize(
    "factory",
    [
        lambda: Series("a", x=[1, 2], y=[1]),
        lambda: Series("a", x=[1], y=[1], charts=[Heatmap("x")]),
        lambda: Matrix("a", rows=["a"], columns=["b", "c"], values=[[1]]),
        lambda: Table("a", columns=["a"], rows=[[1, 2]]),
        lambda: Network("a", nodes=[{"id": "a"}], links=[{"source": "a", "target": "z"}]),
        lambda: Measure("a", float("nan")),
        lambda: Output(measures=[Measure("a", 1), Measure("a", 2)]),
    ],
)
def test_inconsistent_data_is_rejected(factory):
    with pytest.raises(ValidationError):
        factory()
