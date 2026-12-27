"""What sets the 14 opening letters apart from the 14 others?"""

import numpy as np
import pandas as pd

from backend.corpus.letters import ALPHABET
from backend.explore import normal_scores
from backend.explore.vocabulary import CLASSES, SIFAT
from backend.formats import (
    Bars,
    Distribution,
    Heatmap,
    Histogram,
    Lead,
    Matrix,
    Measure,
    Output,
    Parallel,
    Points,
    Radar,
    Scatter,
    Series,
    Table,
    TableView,
)
from backend.nature.letters import ABJAD

LEAD = Lead(
    title="Choix des lettres : pourquoi ces 14 parmi les 28 ?",
    hypothesis="Deux questions, face à 14 lettres tirées au hasard parmi les 28.\n\n"
    "- **Moitiés** : selon الزمخشري (الكشاف، سورة البقرة، الآية 1), les 14 lettres contiennent la "
    "moitié de chaque classe : المهموسة، الشديدة، المطبقة، المستعلية، القلقلة. On mesure l'écart "
    "total à la moitié ; un écart plus petit qu'au hasard appuierait l'observation.\n"
    "- **Propriétés** : fréquence, place dans le mot, répétition, rang dans l'alphabet, classe. "
    "Les 14 lettres s'y distinguent-elles des 14 autres ?\n\n"
    "**p corrigée** : comparée à la meilleure propriété de chaque tirage, puis doublée car il y a "
    "deux questions. Une des quatre pistes de l'élargissement : seuil de 1,25 %.\n\n"
    "L'observation des moitiés a été faite en regardant les lettres : une classe où elle échoue "
    "a pu être passée sous silence, ce que ce calcul ne peut pas corriger. ا compte pour la همزة.",
    family="phonetics",
    origin="literature",
    status="proposed",
    conclusion="**Un écart sous le seuil** (exécution 46) : 3 des 14 lettres d'ouverture portent des "
    "points (ق ن ي), contre 12 des 14 autres ; p corrigée 0,7 %.\n\n"
    "À ne pas prendre pour une découverte : les 14 lettres étaient connues quand la classe "
    "المنقوطة a été ajoutée, ce qu'aucune correction ne compense. Une explication "
    "simple reste à vérifier : les points distinguent des lettres de même forme, et les "
    "ouvertures n'emploieraient qu'une lettre par forme.\n\n"
    "**Moitiés** : les 14 lettres sont au plus près de la moitié des cinq classes (écart 1, le "
    "minimum possible), ce qui arrive dans 2,5 % des tirages. C'est au-dessus du seuil. "
    "L'exécution 40 donnait 93 % par erreur de calcul, corrigée depuis.",
    parameters={"draws": 20000},
)


def properties(corpus) -> pd.DataFrame:
    """One row per letter."""
    words = corpus.words[~corpus.words.opening].form.map(corpus.letters)
    words = words[words != ""]
    n = corpus.counts().sum()
    at = {x: words.str.count(x) for x in ALPHABET}
    return pd.DataFrame(
        {
            "fréquence": [n[x] for x in ALPHABET],
            "début de mot (%)": [100 * (words.str[0] == x).sum() / n[x] for x in ALPHABET],
            "fin de mot (%)": [100 * (words.str[-1] == x).sum() / n[x] for x in ALPHABET],
            "répétée dans le mot (%)": [100 * (at[x] > 1).sum() / (at[x] > 0).sum() for x in at],
            "rang هجائي": range(1, 29),
            "rang أبجد": [ABJAD.index(x) + 1 for x in ALPHABET],
        }
        | {name: [float(x in members) for x in ALPHABET] for name, members in CLASSES.items()},
        index=list(ALPHABET),
        dtype=float,
    )


def imbalance(chosen: np.ndarray) -> np.ndarray:
    """Distance to half of each class, in letters, summed over the five classes."""
    # Integers: a product of booleans would say "at least one" instead of counting.
    classes = np.array([[x in c for x in ALPHABET] for c in SIFAT.values()], dtype=int)
    return np.abs(chosen.astype(int) @ classes.T - classes.sum(axis=1) / 2).sum(axis=-1)


def compute(corpus, parameters) -> Output:
    draws, rng = parameters["draws"], corpus.rng
    if not 100 <= draws <= 200_000:
        raise ValueError("le nombre de tirages doit être compris entre 100 et 200 000")
    table = properties(corpus)
    chosen = np.array([x in corpus.opening_letters for x in ALPHABET])
    moved = rng.permuted(np.tile(chosen, (draws, 1)), axis=1)

    data = normal_scores(table.to_numpy())
    data = (data - data.mean(axis=0)) / data.std(axis=0)
    # Mean of 14 values among 28, drawn without replacement: its variance is 1/27.
    scores, simulated = (m @ data / 14 * np.sqrt(27) for m in (chosen, moved))
    best = np.abs(simulated).max(axis=1)
    p_alone = (1 + (np.abs(simulated) >= np.abs(scores) - 1e-9).sum(axis=0)) / (draws + 1)
    p_corrected = (1 + (best[:, None] >= np.abs(scores) - 1e-9).sum(axis=0)) / (draws + 1)

    gap, gaps = imbalance(chosen), imbalance(moved)
    p_halves = (1 + (gaps <= gap + 1e-9).sum()) / (draws + 1)
    every = np.array([[x in members for x in ALPHABET] for members in CLASSES.values()])
    groups = ["lettre d'ouverture" if c else "autre lettre" for c in chosen]
    return Output(
        measures=[
            Measure("p_corrected", min(1, 2 * min(p_corrected.min(), p_halves))),
            Measure("p_halves", p_halves),
            Measure("p_properties", p_corrected.min()),
            Measure("best_score", np.abs(scores).max()),
            Measure("properties", len(scores)),
        ],
        results=[
            Series(
                "classes",
                x=list(CLASSES),
                series={
                    "lettres d'ouverture": (every & chosen).sum(axis=1),
                    "autres lettres": (every & ~chosen).sum(axis=1),
                },
                charts=[
                    Bars(title="Partage de chaque classe de lettres", y_label="Lettres"),
                    Radar(title="Partage de chaque classe de lettres, en radar"),
                ],
            ),
            Distribution(
                "imbalance",
                draws=gaps,
                observed=gap,
                bins=np.arange(gaps.min() - 0.25, gaps.max() + 0.5, 0.5),
                charts=[
                    Histogram(
                        title="Écart total à la moitié, avec 14 lettres au hasard",
                        x_label="Écart (lettres)",
                        y_label="Tirages",
                    )
                ],
            ),
            Table(
                "properties",
                columns=[
                    "Propriété",
                    "Moyenne des 14",
                    "Moyenne des autres",
                    "Score",
                    "p seule",
                    "p corrigée",
                ],
                rows=[
                    [name, table[name][chosen].mean(), table[name][~chosen].mean(), *found]
                    for name, *found in zip(table, scores, p_alone, p_corrected, strict=True)
                ],
                charts=[TableView(title="Les 14 lettres face aux 14 autres")],
            ),
            Points(
                "frequency",
                points=[
                    {"x": f, "y": s, "label": x, "group": g}
                    for f, s, x, g in sorted(
                        zip(
                            table["fréquence"],
                            table["début de mot (%)"],
                            ALPHABET,
                            groups,
                            strict=True,
                        ),
                        key=lambda p: p[3] == "autre lettre",
                    )
                ],
                charts=[
                    Scatter(
                        title="Les 28 lettres : fréquence et place en début de mot",
                        x_label="Occurrences",
                        y_label="Début de mot (%)",
                    )
                ],
            ),
            Matrix(
                "profile",
                rows=list(ALPHABET),
                columns=list(table),
                values=data,
                charts=[
                    Heatmap(title="Propriétés des 28 lettres, en écarts-types", midpoint=0),
                    Parallel(title="Propriétés des 28 lettres, en parallèle"),
                ],
            ),
            Distribution(
                "best_by_chance",
                draws=best,
                observed=np.abs(scores).max(),
                charts=[
                    Histogram(
                        title="Meilleur score de propriété, avec 14 lettres au hasard",
                        x_label="Score",
                        y_label="Tirages",
                    )
                ],
            ),
        ],
    )
