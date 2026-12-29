# Hourouf

Outil pour étudier les lettres isolées qui ouvrent 29 sourates du Coran. On y enregistre des **pistes** (hypothèses, `lead` dans le code), ce poste les **calcule**, une base **stocke** les résultats et un site les **affiche**.

**Phase actuelle : construire l'outil.** Ne pas chercher de sens aux lettres tant que l'outil n'est pas en place.

> Statut : outil en place (corpus, worker, API, site, une piste d'exemple par format, exploration automatique, export des graphes en images).

## Commandes

| Commande | Effet |
|---|---|
| `make install` | Dépendances, base et corpus (une fois). |
| `make dev` | API, worker et site sur http://localhost:5173. |
| `.venv/bin/python -m backend.launch <slug> letter=ن seed=1` | Dépose un calcul depuis le terminal (`--all` pour toutes les pistes). |
| `/explorer` (dans Claude Code) | Un tour de recherche : hypothèse, propriété, calcul, conclusion. |
| `make corpus` | Reconstruit le corpus ; les pistes et exécutions sont gardées. |
| `make warsh` | Télécharge la lecture ورش, pour un usage local. |
| `make images` | Dessine tous les graphes de toutes les pistes en PNG dans `graphs/` (page d'accueil : `graphs/index.html`). |
| `make types` | Régénère `frontend/src/api/types.ts` après un changement de l'API ou des formats. |
| `make check` | Tests, style et compilation du site. |

## Vue d'ensemble

```
 Claude écrit une piste            Toi, dans le navigateur
 leads/xxx.py                      React + ECharts
        │                                 ▲ │
        │                        résultats│ │« Lancer »
        ▼                                 │ ▼
   Worker Python ◄──── SQLite ────► API FastAPI
   (calcul, NumPy)   hourouf.db
```

- **Claude** propose les pistes et écrit leur code.
- **Ce poste** exécute le worker, qui fait tous les calculs.
- **La base** relie les deux : l'API y dépose une demande de calcul, le worker la prend et y écrit le résultat.

## Stack

| Couche | Choix | Pourquoi |
|---|---|---|
| Front | React + TypeScript + Vite | Le plus grand choix de librairies. Site local, donc pas besoin de rendu serveur (Next.js). |
| Composants | shadcn/ui + Tailwind | Composants complets dont le code est dans le repo, donc modifiables. Tailwind gère l'arabe de droite à gauche. |
| Graphes | Apache ECharts | Une seule librairie pour courbes, barres, histogrammes, cartes de chaleur, boxplots et réseaux, avec zoom et infobulles. |
| Tableaux | TanStack Table | Tri, filtres et regroupements pour la liste des pistes. |
| Données et navigation | TanStack Query + Router | Cache, rafraîchissement pendant un calcul, filtres conservés dans l'URL. |
| API | FastAPI + Pydantic | Même langage que le calcul. Valide les formats et génère les types TypeScript du front. |
| Calcul | Python, NumPy, SciPy, pandas | Standard pour les statistiques et le traitement de texte. |
| Base | SQLite, via SQLAlchemy + Alembic | Voir ci-dessous. |

**Pourquoi SQLite et pas PostgreSQL ?** Un seul utilisateur, un corpus de 6 236 versets, et un seul worker qui écrit. SQLite tient dans un fichier, sans serveur, et sait interroger du JSON. SQLAlchemy et Alembic facilitent le passage à PostgreSQL s'il faut un jour plusieurs utilisateurs.

## Modèle de la base

```mermaid
erDiagram
    source   ||--o{ text : fournit
    text     ||--o{ verse : contient
    surah    ||--o{ verse : contient
    surah    ||--o{ opening : "commence par"
    verse    ||--o{ word : contient
    text     ||--o{ convention : "se compte selon"
    convention ||--o{ letter_count : produit
    surah    ||--o{ letter_count : ""

    lead    ||--o{ run : "est calculée par"
    run     ||--o{ measure : "produit (nombres)"
    run     ||--o{ result : "produit (données)"
    result  ||--o{ chart : "s'affiche en"
```

### Partie 1 : le corpus

| Table | Colonnes principales | Pourquoi |
|---|---|---|
| `source` | name, url, license, sha256 | Savoir d'où vient chaque donnée. |
| `text` | code (`hafs-uthmani`, `hafs-imlai`, `warsh`), source_id | Plusieurs graphies et lectures cohabitent. |
| `surah` | number, name_ar, name_fr, period, revelation_order | Propriétés communes à tous les textes. |
| `opening` | surah, position, letter | Une ligne par lettre d'ouverture (78 au total), pour les croiser en SQL. |
| `verse` | text_id, surah, number, content, basmala | Texte original, jamais modifié. La بسملة est à part, car Tanzil la colle au verset 1. |
| `word` | verse_id, position, form, opening, root, lemma, category | Pistes sur le vocabulaire et la grammaire. |
| `convention` | text_id, code, rules (JSON) | Façon de compter : همزة، ألف خنجرية، تاء مربوطة، بسملة. |
| `letter_count` | convention_id, surah, letter, n, n_opening | Comptages calculés une fois, réutilisés par les pistes et les graphes. |

`convention` est nécessaire car les comptages en dépendent : mesuré sur les 48 conventions de حفص, le nombre de ا de la sourate 2 va de **3 184 à 5 353** (piste `convention_effect`). Un comptage sans sa convention n'est pas interprétable.

Les règles sont dans `backend/corpus/letters.py`. Par défaut : texte uthmani, همزة comptée comme la lettre qui la porte, ألف خنجرية non comptée, ة comptée ت, بسملة non comptée.

### Partie 2 : les pistes et leurs résultats

```sql
CREATE TABLE lead (                       -- une piste
  id          INTEGER PRIMARY KEY,
  slug        TEXT NOT NULL UNIQUE,       -- = nom du fichier leads/<slug>.py
  title       TEXT NOT NULL,
  hypothesis  TEXT NOT NULL,              -- Markdown
  family      TEXT NOT NULL,              -- frequency, phonetics, spelling...
  origin      TEXT NOT NULL,              -- claude, literature, user
  status      TEXT NOT NULL DEFAULT 'proposed',  -- proposed, kept, rejected
  conclusion  TEXT,
  parameters  TEXT NOT NULL DEFAULT '{}', -- réglables au lancement, avec leur défaut
  created_at  TEXT NOT NULL
);

CREATE TABLE run (                        -- une exécution ; sert aussi de file d'attente
  id                 INTEGER PRIMARY KEY,
  lead_id            INTEGER NOT NULL REFERENCES lead(id),
  state              TEXT NOT NULL DEFAULT 'pending',  -- pending, running, done, error
  parameters         TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(parameters)),
  seed               INTEGER,             -- tirages aléatoires reproductibles
  git_commit         TEXT,                -- version du code
  corpus_fingerprint TEXT,                -- version des données
  requested_at       TEXT NOT NULL,
  started_at         TEXT,
  finished_at        TEXT,
  error              TEXT
);

CREATE TABLE measure (                    -- un nombre, comparable entre pistes
  id            INTEGER PRIMARY KEY,
  run_id        INTEGER NOT NULL REFERENCES run(id) ON DELETE CASCADE,
  convention_id INTEGER REFERENCES convention(id),
  name          TEXT NOT NULL,            -- effect, p_value...
  value         REAL NOT NULL,
  unit          TEXT
);

CREATE TABLE result (                     -- des données, de format variable
  id      INTEGER PRIMARY KEY,
  run_id  INTEGER NOT NULL REFERENCES run(id) ON DELETE CASCADE,
  name    TEXT NOT NULL,
  format  TEXT NOT NULL,                  -- voir « Formats »
  data    TEXT NOT NULL CHECK (json_valid(data))
);

CREATE TABLE chart (                      -- une façon d'afficher un résultat
  id         INTEGER PRIMARY KEY,
  result_id  INTEGER NOT NULL REFERENCES result(id) ON DELETE CASCADE,
  type       TEXT NOT NULL,               -- bars, line, heatmap...
  title      TEXT NOT NULL,
  options    TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(options)),
  rank       INTEGER NOT NULL DEFAULT 0
);
```

### Pourquoi ce découpage

- **`lead` / `run`** : une piste se recalcule avec d'autres paramètres ou un code corrigé. On garde chaque exécution, échecs compris, au lieu d'écraser la précédente.
- **`run` comme file d'attente** : le worker prend les lignes `pending`. Pas de Redis ni de Celery à installer.
- **`measure` / `result`** : les nombres à trier et comparer entre pistes sont dans de vraies colonnes. Le reste, dont la forme change d'une piste à l'autre, est en JSON.
- **JSON plutôt qu'une table par format** : un nouveau format ne demande pas de migration. Pydantic valide le contenu avant l'écriture.
- **`result` / `chart`** : les mêmes données peuvent s'afficher en carte de chaleur et en barres. Changer un graphe ne relance pas le calcul.

## Formats de résultat

| `format` | Forme de `data` | Graphes possibles (`type`) |
|---|---|---|
| `series` | `{x: [], series: [{name, y: []}]}` | `bars`, `line`, `area`, `step`, `radar`, `scatter`, `heatmap`, `boxplot`, `cumulative`, `ranking` |
| `distribution` | `{edges: [], counts: [], observed}` | `histogram`, `area`, `cumulative`, avec repère |
| `matrix` | `{rows: [], columns: [], values: [[]]}` | `heatmap`, `bubble`, `parallel`, `boxplot`, `ranking` ; `bars`, `line`, `radar`, `cumulative` (8 lignes au plus) |
| `points` | `{points: [{x, y, label, group}]}` | `scatter`, `density`, `boxplot`, `cumulative`, `ranking` |
| `network` | `{nodes: [{id, weight, group}], links: [{source, target, weight}]}` | `network`, `chord`, `heatmap`, `bubble`, `ranking` |
| `table` | `{columns: [], rows: [[]]}` | `table`, triable ; `pairs`, `parallel`, `boxplot`, `ranking` selon les colonnes numériques |
| `passages` | `{passages: [{text, surah, verse, words: []}]}` | `passages` : versets surlignés ; `bars`, `ranking` |
| `links` | `{links: [{group, feature, surahs, score, p_value, p_corrected...}]}` | `links` : liaisons, avec bouton « Examiner » ; `scatter`, `density`, `heatmap`, `bubble`, `boxplot`, `cumulative`, `ranking` |

Tout résultat peut aussi s'afficher en tableau.

Chaque graphe est une fonction sans React (`frontend/src/charts/`), appelée par `build.ts` : le site et les images utilisent donc le même dessin. `build.ts` écarte les types qui ne conviennent pas aux données.

Ajouter un type = son nom dans `backend/formats/`, une fonction de dessin, un cas dans `build.ts`, puis `make types`. Ajouter un format = un schéma Pydantic + sa lecture dans `convert.ts`. Ajouter une piste ne demande **aucun code front**, à part les noms français de ses mesures (voir Règles).

Stocker des données agrégées : un histogramme de 50 classes, pas 100 000 tirages.

## Écrire une piste

Un fichier par piste, avec une fonction `compute`. Le worker recharge le fichier dès qu'il change. Le fichier fait foi, `status` et `conclusion` compris : la base se reconstruit.

```python
# leads/qaf_frequency.py (version courte)
from backend.formats import Bars, Lead, Measure, Output, Series

LEAD = Lead(
    title="Fréquence du ق par sourate",
    hypothesis="Le ق est plus fréquent dans les sourates qui l'ont en ouverture.",
    family="frequency",
    origin="literature",
)

def compute(corpus, parameters) -> Output:
    rate = corpus.rate("ق")              # one value per surah
    return Output(
        measures=[Measure("rate_surah_50", rate[50], unit="%")],
        results=[
            Series("rate", x=corpus.surahs, y=rate,
                   charts=[Bars(title="Part du ق par sourate")]),
        ],
    )
```

- `parameters={"letter": "ق"}` dans `Lead` crée les champs du formulaire de lancement. La convention est toujours réglable.
- `corpus` (voir `backend/corpus/access.py`) donne `rate`, `counts`, `totals`, `verses`, `words`, `info`, `openings` et `under(convention)`. Les comptages **excluent les lettres d'ouverture** sauf `openings=True`.
- Tout tirage aléatoire passe par `corpus.rng`, sinon la graine enregistrée ne sert à rien.

## Explorer

La piste `explore` croise chaque **groupe** de sourates (une lettre, une paire, un trio, une ouverture exacte) avec chaque **propriété** du dossier `features/`. Le moteur est dans `backend/explore/`.

```python
# features/size.py (version courte)
from backend.explore.features import Feature

FEATURE = Feature(
    title="Taille",
    rationale="Pourquoi ce serait lié aux ouvertures, écrit avant le calcul.",
    family="structure",
    origin="claude",
    adjust=False,            # par défaut True : à longueur, période et ordre comparables
    every_convention=False,  # True si la propriété dépend de la façon de compter
)

def compute(corpus):         # une valeur par sourate, ou un DataFrame (une colonne par propriété)
    return corpus.totals()
```

- **p corrigée** : comparée au meilleur score de recherches entières refaites au hasard. C'est la seule à citer.
- **Hasard** : on déplace les ouvertures ; les sourates à lettres qui se suivent bougent ensemble.
- **Conventions** : on garde le score de la convention la moins favorable.
- **Sourates comparées** : celles d'au moins 1 000 lettres, car les parts sont instables dans les plus courtes.
- `explore_check` contrôle l'outil (fausses alertes, liaisons cachées retrouvées) : à relancer après tout changement du moteur.
- `link_detail` examine une liaison sourate par sourate ; sa p-valeur n'est pas corrigée.
- **Propositions de Claude** : le bouton du site appelle l'API Claude (accès à fournir, par exemple `ANTHROPIC_API_KEY`) et écrit dans `features/_proposed/`. Rien n'y est exécuté avant ton accord. Les résultats ne sont pas envoyés, pour éviter de viser une liaison presque trouvée.

## Nature

Quatre pistes `nature_*` comparent les lettres à des données de la nature, rangées dans `sources/nature/` (origines et licences dans son `README.md`). Le moteur est dans `backend/nature/`, séparé de `features/` pour ne pas durcir la correction de l'exploration.

| Piste | Question |
|---|---|
| `nature_surahs` | La sourate n ressemble-t-elle au nᵉ élément, noyau, astre ? |
| `nature_letters` | Les 14 lettres se distinguent-elles des 14 autres, face aux 28 premiers objets ? |
| `nature_constants` | Les nombres tirés des lettres (أبجد, comptages) approchent-ils les constantes physiques ? |
| `nature_check` | Contrôle : fausses alertes et liaisons cachées. À relancer après tout changement de `scan.py` ou `letters.py`. |

- **Deux hasards**, et on garde la p la moins favorable : lettres déplacées, puis listes (ou constantes) déplacées.
- **Seuil** : 1,7 %, car trois pistes cherchent (5 % ÷ 3). Une piste de plus abaisse ce seuil.
- **Nouvelle liste** : une fonction dans `sequences.py`, ajoutée à `LISTS`, choisie avant tout calcul.
- Une coïncidence précise avec une constante ne prouve rien : lire la colonne « Hasard aussi précis ».

## Somme de contrôle

Trois pistes `checksum*` testent si les ouvertures contrôlent le texte, comme la clé d'un code. Le moteur est dans `backend/checksum/`.

| Piste | Question |
|---|---|
| `checksum` | Une somme sur le texte, modulo m, retombe-t-elle sur une valeur tirée de l'ouverture ? |
| `checksum_bits` | Le choix des 29 sourates, ou des 14 lettres, suit-il un reste modulo m (parité...) ? |
| `checksum_check` | Contrôle : fausses alertes et sommes cachées. À relancer après tout changement du moteur. |

- **Deux hasards**, et on garde la p la moins favorable : ouvertures échangées, puis texte remplacé par un texte voisin (même composition, quelques signes en plus ou en moins).
- **Conventions** : on garde la **meilleure**, à l'inverse de l'exploration, car une somme de contrôle n'est juste que sous une seule façon de compter. La correction compte toutes les conventions essayées.
- **Seuil** : 2,5 %, car deux pistes cherchent. Une somme, une valeur ou un modulo de plus se choisit avant tout calcul.
- **Lettres d'ouverture** : exclues, puis incluses dans `checksum`, car une clé peut se compter elle-même ; le hasard les inclut de la même façon.

## Lettres propres

Quatre pistes élargissent la recherche au-delà de l'exploration. Le moteur des trois premières est dans `backend/explore/own.py`.

| Piste | Question |
|---|---|
| `own_letters` | Une sourate contient-elle plus de ses propres lettres ? Un seul test pour les 78 couples. |
| `profile_similarity` | Les sourates qui partagent des lettres ont-elles le même profil de lettres ? |
| `letter_position` | Les lettres d'ouverture se concentrent-elles dans le premier dixième de la sourate ? |
| `letter_choice` | Qu'est-ce qui distingue les 14 lettres des 14 autres ? |
| `own_letters_check` | Contrôle : fausses alertes et effets cachés. À relancer après tout changement de `own.py`. |

- **Seuil** : 1,25 %, car quatre pistes cherchent (5 % ÷ 4). Une piste de plus abaisse ce seuil.
- **Hasard** : celui de l'exploration ; pour `letter_choice`, 14 lettres tirées parmi les 28.

## Autres horizons

Six pistes sortent du comptage des lettres. Le moteur est dans `backend/horizons/`.

| Piste | Question |
|---|---|
| `mushaf_order` | Les sourates de mêmes lettres se suivent-elles plus que leur longueur ne l'explique ? |
| `shared_phrases` | Partagent-elles plus de formules (trois mots de suite) ? |
| `opening_rhyme` | Le nom des lettres (ميم، نون، صاد) rime-t-il avec les versets ? |
| `acronyms` | Des mots qui se suivent épellent-ils l'ouverture par leurs initiales ? |
| `opening_order` | Les lettres d'une ouverture suivent-elles un ordre connu ? |
| `letter_shapes` | Les 14 lettres sont-elles une par tracé, celle sans points ? |
| `horizons_check` | Contrôle des quatre premières. À relancer après tout changement du moteur. |
| `horizons_robustness` | Les résultats sous le seuil tiennent-ils sans un groupe, et face à un hasard plus dur ? |

- **Seuil** : 0,83 %, car six pistes cherchent (5 % ÷ 6). Une piste de plus abaisse ce seuil.
- **Un seul sens** : chaque hypothèse dit d'avance dans quel sens va l'écart, sauf `opening_order`.
- **Épreuve** : un résultat sous le seuil n'est retenu (`kept`) que s'il passe aussi `horizons_robustness`.
- **Déjà connu** : l'ordre du recueil et l'absence de points avaient été remarqués avant le calcul, ce qu'aucune correction ne compense.

## Images des graphes

`make images` écrit `graphs/<piste>/run-<n>/<résultat>-<type>.png`, pour la dernière exécution de chaque piste et de chaque jeu de paramètres. Le dossier est refait en entier à chaque fois, donc n'y ranger rien d'autre. `images.json` en est la liste, lue par la page `/images` du site. Le dossier est dans git : commiter les images avec le calcul ou le changement de graphe qui les a produites.

## Site

| Page | Contenu |
|---|---|
| `/` | Liste des pistes : filtres par famille et statut, tri par mesure, état du dernier calcul. |
| `/leads/:slug` | Hypothèse, bouton « Lancer », mesures, graphes, historique des exécutions. |
| `/explore` | Liaisons trouvées, propriétés testées, propositions de Claude. |
| `/compare` | Une même mesure sur plusieurs pistes ou exécutions. |
| `/images` | Images de `graphs/` en miniatures de taille réglable, filtrées par piste, type ou titre ; un clic agrandit. |
| `/corpus/:surah` | Texte arabe avec surlignage de lettres, et comptages. |

## Arborescence

```
backend/     api/  worker/  explore/ (groupes, scores, correction)  nature/ (données de la nature)  checksum/ (sommes de contrôle)  corpus/ (import, comptage)  models/ (SQLAlchemy)  formats/ (Pydantic)  migrations/
leads/       un fichier Python par piste
features/    un fichier Python par propriété testée ; _proposed/ et _rejected/ ne sont jamais exécutés
frontend/    src/pages/  src/charts/ (un composant par type)  src/components/  src/ui/ (shadcn)
graphs/      images de tous les graphes, dans git : se refait avec `make images`
tests/       sur une base temporaire
sources/     textes d'origine
data/        hourouf.db, hors git : se reconstruit depuis sources/ et leads/
```

## Étapes

Les quatre étapes sont faites. Reste à fournir : le fichier de morphologie (voir Sources).

1. **Corpus** : importer les textes. Contrôles : 6 236 versets, 29 sourates à lettres, 78 lettres, 57 ق dans chacune des sourates 42 et 50 (lettre d'ouverture comprise).
2. **Calcul** : tables, worker, et une piste d'exemple par format.
3. **Site** : liste des pistes, puis page d'une piste avec ses graphes.
4. **Compléments** : comparaison, lecture du corpus, autres lectures (ورش).

## Sources

- **Texte** : [Tanzil](https://tanzil.net/docs/text_license), CC BY 3.0. Copie à l'identique, avec mention et lien vers tanzil.net.
- **Racines et grammaire** : [Quranic Arabic Corpus](https://corpus.quran.com/download/default.jsp), licence GNU. Le formulaire demande une adresse e-mail : téléchargement à faire par l'utilisateur, puis placer `quranic-corpus-morphology-0.4.txt` dans `sources/qac/` et lancer `make corpus`. Sans lui, `root`, `lemma` et `category` restent vides.
- **Nature** : PubChem, AME2020, NIST, JPL et HYG (étoiles, CC BY-SA 4.0), voir `sources/nature/README.md`.
- **Autres lectures** : [KFGQPC](https://github.com/ibnhazm/KFGQPC) (ورش, قالون...). Aucune licence indiquée : à vérifier avant toute publication. `sources/kfgqpc/` est donc hors git.

## Règles pour Claude

- Tout chiffre affiché ou cité vient d'un calcul enregistré en base, jamais de mémoire.
- Ne jamais modifier le texte source : les conventions s'appliquent au moment du comptage.
- Exclure les lettres d'ouverture des comptages qui testent un lien avec elles, sinon le résultat est biaisé.
- Un calcul relancé crée un nouveau `run`.
- **Images** : après tout calcul, ou tout changement d'un graphe, lancer `make images` et commiter `graphs/`. Ce dossier doit toujours contenir les graphes de **tous** les tests, anciens et nouveaux, y compris ceux qui n'ont rien donné.
- **Graphes** : chaque recherche enregistre **tous** ses scores (une `matrix`), pas seulement les meilleurs, et déclare plusieurs graphes en deux dimensions de types différents. Regarder les images produites avant de conclure.
- **Élargir** : quand une recherche ne donne rien, élargir par des idées nouvelles, toutes écrites avant le premier calcul, avec leur contrôle et un seuil divisé par le nombre de pistes.
- **Git** : commiter souvent, par petites étapes cohérentes, et pousser directement sur `main`, sans branche ni pull request et sans attendre qu'on le demande. Lancer `make check` avant de pousser ; ne pas pousser s'il échoue.
- Ne jamais retirer une propriété de `features/` parce qu'elle n'a rien donné, ni en écrire une variante parce qu'elle était presque significative : la correction ne vaudrait plus rien.
- **Langues**, dans les pistes, le site et les fichiers `.md` :
  - noms et lettres arabes **en arabe**, sans translittération : « ق », pas « qāf » ; « تاء مربوطة », pas « tāʾ marbūṭa » ;
  - explications **en français** : hypothèses, conclusions, titres, axes, interface, messages d'erreur ;
  - code **en anglais** : noms, commentaires, identifiants enregistrés (`p_value`, `frequency`...).
- Le nom français d'une mesure, d'un paramètre ou d'une famille se déclare dans `LABELS` (`frontend/src/lib/format.ts`). Sans cela, l'identifiant anglais s'affiche.
