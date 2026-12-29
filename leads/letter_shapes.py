"""Are the 14 letters one per written shape, and the undotted one?"""

import numpy as np

from backend.formats import (
    Bars,
    Heatmap,
    Lead,
    Matrix,
    Measure,
    Output,
    Series,
    Table,
    TableView,
)
from backend.horizons.shapes import DOTTED, SHAPES, distinct_shapes, undotted_choices

LEAD = Lead(
    title="Tracés : une lettre par forme, celle sans points ?",
    hypothesis="La piste `letter_choice` a vu que les lettres d'ouverture ont peu de points, sans "
    "l'expliquer. Les points distinguent des lettres de même tracé (ح ج خ). D'où deux questions :\n\n"
    "- **Une par forme** : les 14 lettres couvrent-elles plus de tracés différents que 14 lettres "
    "tirées parmi les 28 ? Avec les tracés de la lettre isolée, puis du milieu de mot, où ن et ي "
    "rejoignent ب ; on garde la p la moins favorable.\n"
    "- **La lettre sans points** : dans les tracés qui mêlent lettres avec et sans points, "
    "l'ouverture prend-elle celle sans points plus souvent qu'au hasard ?\n\n"
    "Probabilités exactes, sans tirage, doublées car il y a deux questions. Une des six pistes "
    "« autres horizons » : seuil de 0,83 % (5 % divisés par six).\n\n"
    "**Ce n'est pas une découverte à l'aveugle** : les lettres étaient connues avant d'écrire la "
    "question, et l'absence de lettres à points est déjà notée par Stewart (cité par Wikipédia, "
    "*Muqatta'at*). Le calcul mesure la régularité, il ne la prouve pas.",
    family="spelling",
    origin="literature",
    status="proposed",
    conclusion=(
        "**Régulier, mais au-dessus du seuil** (exécution 48) : p corrigée 2,1 %. Les "
        "14 lettres couvrent 14 tracés différents sur 18, le maximum possible (p 1,4 "
        "%). Dans les six tracés qui mêlent lettres avec et sans points, l'ouverture "
        "prend chaque fois celle sans points (p 1 %) : c'est le résultat le plus fort "
        "que ce test puisse donner, car il n'a que six tracés.\n\nCela décrit l'écart vu "
        "par `letter_choice` : les trois lettres à points (ق ن ي) sont seules de leur "
        "tracé quand elles sont isolées."
    ),
)


def compute(corpus, parameters) -> Output:
    chosen = set(corpus.opening_letters)
    laws, covered = {}, {}
    for way, shapes in SHAPES.items():
        laws[way] = distinct_shapes(shapes, len(chosen))
        covered[way] = sum(bool(chosen & set(s)) for s in shapes)
    p_shapes = max(law[covered[way] :].sum() for way, law in laws.items())

    isolated = SHAPES["lettre isolée"]
    mixed = [s for s in isolated if 0 < len(set(s) & DOTTED) < len(s) and chosen & set(s)]
    taken = [s for s in mixed if len(chosen & set(s)) == 1]
    undotted = sum(not chosen & set(s) & DOTTED for s in taken)
    choice = undotted_choices(taken)
    p_undotted = choice[undotted:].sum()
    size = max(map(len, isolated))
    return Output(
        measures=[
            Measure("p_corrected", min(1, 2 * min(p_shapes, p_undotted))),
            Measure("p_one_per_shape", p_shapes),
            Measure("p_undotted", p_undotted),
            Measure("shapes_covered", covered["lettre isolée"]),
            Measure("shapes_covered_inside", covered["milieu de mot"]),
        ],
        results=[
            Matrix(
                "letters",
                rows=isolated,
                columns=[f"lettre {i + 1}" for i in range(size)],
                values=[
                    [(2 if x in chosen else 1) * (-1 if x in DOTTED else 1) for x in shape]
                    + [np.nan] * (size - len(shape))
                    for shape in isolated
                ],
                charts=[
                    Heatmap(
                        title="Tracés : ±2 = lettre d'ouverture, ±1 = autre, négatif = avec points",
                        y_label="Lettres de même tracé",
                        midpoint=0,
                    )
                ],
            ),
            Table(
                "shapes",
                columns=["Tracé", "Lettres", "Lettres d'ouverture", "Dont avec points"],
                rows=[
                    [
                        " ".join(s),
                        len(s),
                        " ".join(x for x in s if x in chosen) or "–",
                        len(chosen & set(s) & DOTTED),
                    ]
                    for s in isolated
                ],
                charts=[TableView(title="Les 18 tracés de la lettre isolée")],
            ),
            Series(
                "distinct_shapes",
                x=list(range(max(map(len, laws.values())))),
                series={
                    f"{way} (observé : {covered[way]})": np.pad(
                        100 * law, (0, max(map(len, laws.values())) - len(law))
                    )
                    for way, law in laws.items()
                },
                charts=[
                    Bars(
                        title="Tracés couverts par 14 lettres tirées au hasard",
                        x_label="Tracés différents",
                        y_label="Probabilité",
                        unit="%",
                    )
                ],
            ),
            Series(
                "undotted",
                x=list(range(len(choice))),
                series={f"hasard (observé : {undotted})": 100 * choice},
                charts=[
                    Bars(
                        title="Lettres sans points, en prenant une lettre par tracé",
                        x_label="Lettres sans points",
                        y_label="Probabilité",
                        unit="%",
                    )
                ],
            ),
        ],
    )
