"""Example of the `table` format."""

from backend.formats import Lead, Measure, Output, Table, TableView

LEAD = Lead(
    title="Effet de la convention sur un comptage",
    hypothesis="Le nombre d'occurrences d'une lettre dans une sourate dépend de la façon de compter. "
    "Un comptage donné sans sa convention n'est pas interprétable.\n\n"
    "Toutes les conventions sont calculées, quelle que soit celle choisie au lancement. "
    "*Piste d'exemple : elle sert à vérifier l'outil.*",
    family="spelling",
    origin="claude",
    parameters={"letter": "ا", "surah": 2},
)

HAMZA = {"seat": "lettre qui la porte", "separate": "lettre à part", "alif": "comptée ا"}
TEXTS = {"hafs-uthmani": "حفص، عثماني", "hafs-imlai": "حفص، إملائي", "warsh": "ورش"}
MARBUTA = {"ta": "ت", "ha": "ه"}


def compute(corpus, parameters) -> Output:
    letter, surah = parameters["letter"], parameters["surah"]
    rows = []
    for code in corpus.conventions:
        c = corpus.under(code)
        r = c.rules
        rows.append(
            [
                TEXTS.get(c.text, c.text),
                HAMZA[r.hamza],
                "oui" if r.dagger_alif else "non",
                MARBUTA[r.ta_marbuta],
                "oui" if r.basmala else "non",
                c.counts(openings=True).at[surah, letter],
            ]
        )
    n = [row[-1] for row in rows]
    return Output(
        measures=[
            Measure("min_count", min(n)),
            Measure("max_count", max(n)),
            Measure("conventions", len(n)),
        ],
        results=[
            Table(
                "counts",
                columns=["Texte", "همزة", "ألف خنجرية", "تاء مربوطة", "بسملة", "Nombre"],
                rows=rows,
                charts=[TableView(title=f"Nombre de {letter} dans la sourate {surah}")],
            )
        ],
    )
