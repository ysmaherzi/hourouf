"""The nth surah against the nth element, star, asteroid..."""

from backend.formats import Lead, Output
from backend.nature.letters import surah_scan
from backend.nature.report import scan_output

LEAD = Lead(
    title="Nature : ouvertures des sourates, éléments, étoiles et astres",
    hypothesis="Le rang d'une sourate désignerait un objet de la nature : la sourate 26 et le "
    "26ᵉ élément chimique, la 26ᵉ étoile la plus brillante, le 26ᵉ astéroïde... Les sourates "
    "partageant des lettres auraient alors des objets semblables.\n\n"
    "- **Listes** : éléments chimiques, noyaux atomiques, étoiles par éclat et par distance "
    "(position dans le ciel de l'an 610), astéroïdes et comètes numérotés.\n"
    "- **Rang** : numéro de la sourate, puis ordre de révélation.\n"
    "- **Lettres** : les groupes de l'exploration, le nombre de lettres et leur valeur أبجد.\n"
    "- **À rang, longueur et période comparables**, sinon tout ce qui croît avec le rang "
    "semblerait lié.\n"
    "- **p corrigée** : la moins favorable de deux hasards, lettres déplacées ou listes "
    "inventées de même régularité.\n\n"
    "Trois pistes cherchent un lien avec la nature : une seule ne compte que si sa p corrigée "
    "est sous 1,7 % (5 % divisés par trois).",
    family="nature",
    origin="user",
    status="rejected",
    conclusion="Aucune liaison (exécution 26, 2 310 tests) : p corrigée minimum 56 %. La plus forte, "
    "ح et les lanthanides, a un score de 4,7 quand il en faudrait 5,8. Le contrôle (exécution 25) "
    "retrouve 86 % des liaisons cachées d'un écart-type : un lien plus faible a pu échapper.",
    parameters={"draws": 10000},
)


def compute(corpus, parameters) -> Output:
    return scan_output(*surah_scan(corpus), corpus.rng, parameters["draws"])
