"""One group of openings against one property, surah by surah."""

import numpy as np

from backend.explore import Search, find_group, raw_values, read_values
from backend.explore.features import load_feature
from backend.formats import (
    Bars,
    Distribution,
    Histogram,
    Lead,
    Measure,
    Output,
    Points,
    Scatter,
    Series,
)

LEAD = Lead(
    title="Examen d'une liaison",
    hypothesis="Une seule liaison, regardée sourate par sourate. Le bouton « Examiner » de la page "
    "Explorer remplit les paramètres.\n\n"
    "**La p-valeur affichée ici n'est pas corrigée.** Si la liaison a été repérée par "
    "l'exploration, c'est la p corrigée de l'exploration qui compte.\n\n"
    "Groupes : `letters:حم` (contient ces lettres), `exact:الم` (ouverture exacte), `any` (toutes).",
    family="exploration",
    origin="claude",
    parameters={
        "group": "letters:ق",
        "feature": "letter_rate:ق",
        "draws": 5000,
        "min_letters": 1000,
    },
)


def compute(corpus, parameters) -> Output:
    group = find_group(corpus, parameters["group"])
    slug, _, name = parameters["feature"].partition(":")
    feature = load_feature(slug)
    raw = raw_values(corpus, feature, name)
    values = read_values(corpus, [feature])
    chosen = [c.id for c in values.columns].index(parameters["feature"])
    values.columns, values.arrays = [values.columns[chosen]], [values.arrays[chosen]]
    search = Search(corpus, [group], values, parameters["min_letters"])
    draws = parameters["draws"]
    if not 100 <= draws <= 100_000:
        raise ValueError("le nombre de tirages doit être compris entre 100 et 100 000")
    score = search.score(search.members)[0, 0]
    simulated = np.concatenate([z[:, 0, 0] for z in search.simulate(corpus.rng, draws)])
    p = (1 + (np.abs(simulated) >= abs(score) - 1e-9).sum()) / (draws + 1)
    label = values.columns[0].label
    raw, totals = raw[search.surahs], corpus.totals()
    inside = raw.index.isin(group.surahs)
    return Output(
        measures=[
            Measure("score", score),
            Measure("p_value", p),
            Measure("mean_in_group", raw[inside].mean()),
            Measure("mean_elsewhere", raw[~inside].mean()),
            Measure("surahs_involved", len(group.surahs)),
        ],
        results=[
            Series(
                "values",
                x=search.surahs,
                series={group.label: raw.where(inside), "autres sourates": raw.where(~inside)},
                charts=[Bars(title=label, x_label="Sourate", y_label=label, stacked=True)],
            ),
            Points(
                "length",
                points=[
                    {
                        "x": totals[s],
                        "y": raw[s],
                        "label": f"{s}. {corpus.info.name_ar[s]}",
                        "group": group.label if s in group.surahs else "autres sourates",
                    }
                    for s in sorted(search.surahs, key=lambda s: s not in group.surahs)
                ],
                charts=[
                    Scatter(
                        title="Selon la longueur de la sourate",
                        x_label="Nombre de lettres",
                        y_label=label,
                    )
                ],
            ),
            Distribution(
                "scores",
                draws=simulated,
                observed=score,
                charts=[
                    Histogram(
                        title="Score obtenu en déplaçant les ouvertures au hasard",
                        x_label="Score",
                        y_label="Tirages",
                    )
                ],
            ),
        ],
    )
