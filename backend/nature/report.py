"""The output shared by the leads that set the letters against lists."""

import numpy as np

from backend.formats import (
    Distribution,
    Heatmap,
    Histogram,
    Matrix,
    Measure,
    Output,
    Table,
    TableView,
)
from backend.nature.scan import Scan

SHOWN = 300


def scan_output(scan: Scan, names: list[str], columns: list[str], rng, draws: int) -> Output:
    found = scan.run(rng, draws)
    size = np.abs(found.scores)
    order = np.argsort(-size, axis=None, kind="stable")[:SHOWN]
    rows = [
        [
            names[i],
            columns[j],
            found.scores[i, j],
            found.p_values[i, j],
            found.p_corrected[i, j],
        ]
        for i, j in zip(*np.unravel_index(order, size.shape), strict=True)
    ]
    return Output(
        measures=[
            Measure("links_found", (found.p_corrected <= 0.05).sum()),
            Measure("p_corrected", found.p_corrected.min()),
            Measure("p_letters_moved", found.p_by_chance[0].min()),
            Measure("p_random_lists", found.p_by_chance[1].min()),
            Measure("best_score", size.max()),
            Measure("score_needed", np.quantile(found.best_by_chance, 0.95)),
            Measure("tests", size.size),
            Measure("properties", len(columns)),
        ],
        results=[
            Table(
                "links",
                columns=["Lettres", "Nature", "Score", "p seule", "p corrigée"],
                rows=rows,
                charts=[TableView(title="Liaisons les plus fortes")],
            ),
            Matrix(
                "scores",
                rows=columns,
                columns=names,
                values=found.scores.T,
                charts=[Heatmap(title="Tous les scores", x_label="Lettres", midpoint=0)],
            ),
            Distribution(
                "best_by_chance",
                draws=found.best_by_chance,
                observed=size.max(),
                charts=[
                    Histogram(
                        title="Meilleur score d'une recherche entière faite au hasard",
                        x_label="Score",
                        y_label="Tirages",
                    )
                ],
            ),
        ],
    )
