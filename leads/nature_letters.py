"""The nth letter of the alphabet against the nth element, star, part of the sky..."""

from backend.formats import Lead, Output
from backend.nature.letters import letter_scan
from backend.nature.report import scan_output

LEAD = Lead(
    title="Nature : les 14 lettres parmi les 28, éléments, étoiles et ciel",
    hypothesis="14 lettres sur 28 ouvrent des sourates. Le rang de la lettre désignerait un objet "
    "de la nature, et les 14 lettres choisies auraient des objets différents des 14 autres.\n\n"
    "- **Rang** : ordre هجائي (ا ب ت ث...) et ordre أبجد (ا ب ج د...).\n"
    "- **Listes** : celles de la piste sur les sourates, plus le zodiaque coupé en 28 parts "
    "égales depuis le point vernal de l'an 610, à la manière des 28 منازل القمر.\n"
    "- **Lettres** : ouvre une sourate ou non, nombre de sourates, nombre d'ouvertures.\n\n"
    "Même méthode et même seuil (1,7 %) que la piste sur les sourates. Avec 28 lettres "
    "seulement, seul un lien très fort peut être vu.",
    family="nature",
    origin="user",
    status="rejected",
    conclusion="Aucune liaison (exécution 27, 360 tests) : p corrigée minimum 17 %. Les plus fortes "
    "concernent les comètes dans l'ordre أبجد. Le contrôle (exécution 25) ne retrouve que 50 % des "
    "liaisons cachées d'un écart-type : avec 28 lettres, un lien moyen a pu échapper.",
    parameters={"draws": 10000},
)


def compute(corpus, parameters) -> Output:
    return scan_output(*letter_scan(corpus), corpus.rng, parameters["draws"])
