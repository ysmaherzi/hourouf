"""Do the searches for a checksum stay silent without one, and find a hidden one?"""

import numpy as np

from backend.checksum.bits import Bits
from backend.checksum.search import COLUMNS, Search, hide
from backend.checksum.text import corrected, in_threads, read
from backend.formats import Lead, Line, Measure, Output, Series

LEAD = Lead(
    title="Contrôle des recherches de sommes de contrôle",
    hypothesis="Contrôle de l'outil, sous une seule convention. Le vrai texte est remplacé par des "
    "textes voisins, de même composition.\n\n"
    "- **Sans somme de contrôle**, chaque recherche doit se tromper dans 5 % des essais au plus.\n"
    "- **Avec une somme cachée** (nombre de lettres égal à la valeur أبجد de l'ouverture, "
    "modulo 19), on mesure dans combien de sourates elle doit être juste pour être retrouvée au "
    "seuil de 2,5 %.",
    family="checksum",
    origin="claude",
    conclusion="L'outil est fiable (exécution 30, 400 essais) : 4,25 % et 3,5 % de fausses alertes, pour 5 % "
    "admis. Une somme cachée modulo 19 est retrouvée dans 88 % des essais si elle est juste dans 10 "
    "sourates sur 29, et toujours à partir de 12.",
    parameters={"trials": 400, "draws": 199},
)
HIDDEN = [0, 4, 6, 8, 10, 12, 15, 20, 29]


def compute(corpus, parameters) -> Output:
    trials, draws = parameters["trials"], parameters["draws"]
    if not 10 <= trials <= 2000:
        raise ValueError("essais entre 10 et 2 000")
    texts, readings = read(corpus, [corpus.convention])
    (name, text), reading, openings = *texts.items(), readings[0], corpus.openings

    def silent(rng):
        fake = {name: text.neighbours(rng, 1).draw(0)}
        result = []
        for search in (Search(fake, readings, openings, 128), Bits(fake, readings, openings, 30)):
            found = search.run(rng, draws)
            result.append(corrected(found.scores.max(), found.bests) <= 0.05)
        return result

    def spotted(job):
        rng, n = job
        chosen = rng.choice(sorted(openings), n, replace=False)
        fake = hide(text.neighbours(rng, 1).draw(0), reading, openings, 19, chosen)
        search = Search({name: fake}, readings, openings, 128)
        at = next(
            i
            for i, t in enumerate(search.tests)
            if (t.scope.name, COLUMNS[t.column], t.value, t.relation)
            == ("surah", ("total", False), "abjad", 1)
        )
        found = search.run(rng, draws)
        return corrected(found.scores[0, at, 19 - 2], found.bests) <= 0.025

    alarms = 100 * np.mean(in_threads(silent, corpus.rng.spawn(trials)), axis=0)
    each = max(10, trials // 8)
    jobs = [(rng, n) for n in HIDDEN for rng in corpus.rng.spawn(each)]
    hits = np.reshape(in_threads(spotted, jobs), (len(HIDDEN), each))
    return Output(
        measures=[
            Measure("false_alarms_values", alarms[0], unit="%"),
            Measure("false_alarms_bits", alarms[1], unit="%"),
        ],
        results=[
            Series(
                "detection",
                x=HIDDEN,
                y=100 * hits.mean(axis=1),
                charts=[
                    Line(
                        title="Sommes de contrôle cachées retrouvées",
                        x_label="Sourates où la somme cachée est juste, sur 29",
                        y_label="Essais où elle est retrouvée",
                        unit="%",
                    )
                ],
            )
        ],
    )
