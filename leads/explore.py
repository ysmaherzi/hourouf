"""Crosses every group of openings with every property in features/."""

import numpy as np

from backend.explore import Search, all_groups, read_values
from backend.explore.features import load_features
from backend.formats import (
    Distribution,
    Heatmap,
    Histogram,
    Lead,
    Links,
    LinksView,
    Matrix,
    Measure,
    Output,
)

LEAD = Lead(
    title="Exploration : toutes les ouvertures, toutes les propriétés",
    hypothesis="Recherche automatique, sans hypothèse particulière. Chaque groupe de sourates "
    "(une lettre, une paire, un trio, une ouverture exacte) est comparé aux autres sourates "
    "sur chaque propriété du dossier `features/`.\n\n"
    "- **Score** : force de la liaison, à longueur, période et ordre de révélation comparables. "
    "Pour la part des lettres, c'est le score de la convention la moins favorable.\n"
    "- **p corrigée** : probabilité que le hasard donne un score aussi fort *quelque part* dans "
    "toute la recherche. C'est elle qui compte. En dessous de 5 %, la liaison mérite un examen.\n"
    "- **p seule** : sans correction. Beaucoup sont petites par pur hasard.\n\n"
    "Les groupes d'une seule sourate (ك, ن) sont écartés : aucun test ne peut conclure sur eux.",
    family="exploration",
    origin="claude",
    status="proposed",
    conclusion="Aucune liaison significative (exécution 41, 2 223 tests, 117 propriétés) : p corrigée "
    "minimum 32 %. La plus forte est la mention du Livre dans les trois premiers versets, avec un "
    "score de 4,2 quand il en faudrait 4,8.",
    parameters={"draws": 5000, "min_letters": 1000, "min_surahs": 2, "every_convention": True},
)
SHOWN = 500


def compute(corpus, parameters) -> Output:
    features = load_features()
    groups = all_groups(corpus, parameters["min_surahs"])
    values = read_values(corpus, features, parameters["every_convention"])
    search = Search(corpus, groups, values, parameters["min_letters"])
    found = search.run(corpus.rng, parameters["draws"])
    size = np.abs(found.scores)
    order = np.argsort(-size, axis=None, kind="stable")[:SHOWN]
    links = []
    for i, j in zip(*np.unravel_index(order, size.shape), strict=True):
        group, column = groups[i], search.columns[j]
        links.append(
            {
                "group": group.id,
                "group_label": group.label,
                "surahs": group.surahs,
                "feature": column.id,
                "feature_label": column.label,
                "family": column.family,
                "score": found.scores[i, j],
                "p_value": found.p_values[i, j],
                "p_corrected": found.p_corrected[i, j],
            }
        )
    results = [
        Links("links", links=links, charts=[LinksView(title="Liaisons les plus fortes")]),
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
    ]
    letters = [i for i, g in enumerate(groups) if g.id.startswith("letters:") and len(g.id) == 9]
    rates = {c.id.removeprefix("letter_rate:"): j for j, c in enumerate(search.columns)}
    shown = [x for x in corpus.opening_letters if x in rates]
    if letters and shown:
        results.append(
            Matrix(
                "letters",
                rows=[groups[i].label.removeprefix("contient ") for i in letters],
                columns=shown,
                values=found.scores[np.ix_(letters, [rates[x] for x in shown])],
                charts=[
                    Heatmap(
                        title="Lettre d'ouverture et part des lettres dans la sourate",
                        x_label="Lettre comptée",
                        y_label="Lettre d'ouverture",
                        midpoint=0,
                    )
                ],
            )
        )
    # Every test, significant or not: one matrix per file of features/.
    for feature in features:
        chosen = [j for j, c in enumerate(search.columns) if c.id.split(":")[0] == feature.slug]
        if chosen:
            title = feature.declared.title
            results.append(
                Matrix(
                    f"scores_{feature.slug}",
                    rows=[search.columns[j].label.removeprefix(f"{title} : ") for j in chosen],
                    columns=[g.label.removeprefix("contient ") for g in groups],
                    values=found.scores[:, chosen].T,
                    charts=[
                        Heatmap(title=f"{title} : tous les scores", x_label="Groupe", midpoint=0)
                    ],
                )
            )
    return Output(
        measures=[
            Measure("links_found", (found.p_corrected <= 0.05).sum()),
            Measure("best_score", size.max()),
            Measure("score_needed", np.quantile(found.best_by_chance, 0.95)),
            Measure("p_corrected", found.p_corrected.min()),
            Measure("tests", size.size),
            Measure("groups", len(groups)),
            Measure("properties", len(search.columns)),
            Measure("surahs_compared", len(search.surahs)),
        ],
        results=results,
    )
