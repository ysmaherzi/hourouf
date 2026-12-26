import numpy as np
import pytest
from pydantic import ValidationError

from backend.formats import Chaleur, Distribution, Matrice, Mesure, Reseau, Serie, Sortie, Tableau


def test_numpy_et_nan():
    r = Serie("a", x=np.arange(3), y=np.array([1.5, np.nan, np.inf]))
    assert r.donnees.x == [0, 1, 2]
    assert r.donnees.series[0].y == [1.5, None, None]
    assert r.graphiques[0].type == "barres"


def test_distribution_agregee():
    d = Distribution("a", tirages=np.zeros(1000), observe=2).donnees
    assert len(d.effectifs) == 50 and sum(d.effectifs) == 1000


@pytest.mark.parametrize(
    "fabrique",
    [
        lambda: Serie("a", x=[1, 2], y=[1]),
        lambda: Serie("a", x=[1], y=[1], graphiques=[Chaleur("x")]),
        lambda: Matrice("a", lignes=["a"], colonnes=["b", "c"], valeurs=[[1]]),
        lambda: Tableau("a", colonnes=["a"], lignes=[[1, 2]]),
        lambda: Reseau("a", noeuds=[{"id": "a"}], liens=[{"source": "a", "cible": "z"}]),
        lambda: Mesure("a", float("nan")),
        lambda: Sortie(mesures=[Mesure("a", 1), Mesure("a", 2)]),
    ],
)
def test_donnees_incoherentes_refusees(fabrique):
    with pytest.raises(ValidationError):
        fabrique()
