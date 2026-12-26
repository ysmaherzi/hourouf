# Hourouf

Outil pour étudier les lettres isolées qui ouvrent 29 sourates du Coran. On y enregistre des **pistes** (hypothèses), ce poste les **calcule**, une base **stocke** les résultats et un site les **affiche**.

**Phase actuelle : construire l'outil.** Ne pas chercher de sens aux lettres tant que l'outil n'est pas en place.

> Statut : outil en place (corpus, worker, API, site, une piste d'exemple par format).

## Commandes

| Commande | Effet |
|---|---|
| `make installer` | Dépendances, base et corpus (une fois). |
| `make dev` | API, worker et site sur http://localhost:5173. |
| `.venv/bin/python -m backend.lancer <slug> lettre=ن graine=1` | Dépose un calcul depuis le terminal (`--toutes` pour toutes les pistes). |
| `make corpus` | Reconstruit le corpus ; les pistes et exécutions sont gardées. |
| `make warsh` | Télécharge la lecture Warsh, pour un usage local. |
| `make types` | Régénère `frontend/src/api/types.ts` après un changement de l'API ou des formats. |
| `make verifier` | Tests, style et compilation du site. |

## Vue d'ensemble

```
 Claude écrit une piste            Toi, dans le navigateur
 pistes/xxx.py                     React + ECharts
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
    source   ||--o{ texte : fournit
    texte    ||--o{ verset : contient
    sourate  ||--o{ verset : contient
    sourate  ||--o{ ouverture : "commence par"
    verset   ||--o{ mot : contient
    texte    ||--o{ convention : "se compte selon"
    convention ||--o{ compte_lettre : produit
    sourate  ||--o{ compte_lettre : ""

    piste     ||--o{ execution : "est calculée par"
    execution ||--o{ mesure : "produit (nombres)"
    execution ||--o{ resultat : "produit (données)"
    resultat  ||--o{ graphique : "s'affiche en"
```

### Partie 1 : le corpus

| Table | Colonnes principales | Pourquoi |
|---|---|---|
| `source` | nom, url, licence, sha256 | Savoir d'où vient chaque donnée. |
| `texte` | code (`hafs-uthmani`, `hafs-imlai`, `warsh`), source_id | Plusieurs graphies et lectures cohabitent. |
| `sourate` | numero, nom_ar, nom_fr, periode, ordre_revelation | Propriétés communes à tous les textes. |
| `ouverture` | sourate, position, lettre | Une ligne par lettre (78 au total), pour les croiser en SQL. |
| `verset` | texte_id, sourate, numero, contenu, basmala | Texte original, jamais modifié. La basmala est à part, car Tanzil la colle au verset 1. |
| `mot` | verset_id, position, forme, ouverture, racine, lemme, categorie | Pistes sur le vocabulaire et la grammaire. |
| `convention` | texte_id, code, regles (JSON) | Façon de compter : hamza, alif suscrit, tāʾ marbūṭa, basmala. |
| `compte_lettre` | convention_id, sourate, lettre, n, n_ouverture | Comptages calculés une fois, réutilisés par les pistes et les graphes. |

`convention` est nécessaire car les comptages en dépendent : mesuré sur les 48 conventions Ḥafṣ, le nombre d'alifs de la sourate 2 va de **3 184 à 5 353** (piste `effet_convention`). Un comptage sans sa convention n'est pas interprétable.

Les règles sont dans `backend/corpus/lettres.py`. Par défaut : texte uthmani, hamza comptée comme la lettre qui la porte, alif suscrit non compté, ة comptée ت, basmala non comptée.

### Partie 2 : les pistes et leurs résultats

```sql
CREATE TABLE piste (
  id          INTEGER PRIMARY KEY,
  slug        TEXT NOT NULL UNIQUE,       -- = nom du fichier pistes/<slug>.py
  titre       TEXT NOT NULL,
  hypothese   TEXT NOT NULL,              -- Markdown
  famille     TEXT NOT NULL,              -- frequence, phonetique, graphie...
  origine     TEXT NOT NULL,              -- claude, litterature, utilisateur
  statut      TEXT NOT NULL DEFAULT 'proposee',  -- proposee, retenue, ecartee
  conclusion  TEXT,
  parametres  TEXT NOT NULL DEFAULT '{}', -- réglables au lancement, avec leur défaut
  cree_le     TEXT NOT NULL
);

CREATE TABLE execution (                  -- sert aussi de file d'attente
  id               INTEGER PRIMARY KEY,
  piste_id         INTEGER NOT NULL REFERENCES piste(id),
  etat             TEXT NOT NULL DEFAULT 'en_attente',  -- en_cours, terminee, erreur
  parametres       TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(parametres)),
  graine           INTEGER,               -- tirages aléatoires reproductibles
  commit_git       TEXT,                  -- version du code
  empreinte_corpus TEXT,                  -- version des données
  demande_le       TEXT NOT NULL,
  debut            TEXT,
  fin              TEXT,
  erreur           TEXT
);

CREATE TABLE mesure (                     -- un nombre, comparable entre pistes
  id            INTEGER PRIMARY KEY,
  execution_id  INTEGER NOT NULL REFERENCES execution(id) ON DELETE CASCADE,
  convention_id INTEGER REFERENCES convention(id),
  nom           TEXT NOT NULL,            -- effet, p_valeur...
  valeur        REAL NOT NULL,
  unite         TEXT
);

CREATE TABLE resultat (                   -- des données, de format variable
  id            INTEGER PRIMARY KEY,
  execution_id  INTEGER NOT NULL REFERENCES execution(id) ON DELETE CASCADE,
  nom           TEXT NOT NULL,
  format        TEXT NOT NULL,            -- voir « Formats »
  donnees       TEXT NOT NULL CHECK (json_valid(donnees))
);

CREATE TABLE graphique (                  -- une façon d'afficher un résultat
  id           INTEGER PRIMARY KEY,
  resultat_id  INTEGER NOT NULL REFERENCES resultat(id) ON DELETE CASCADE,
  type         TEXT NOT NULL,             -- barres, courbe, chaleur...
  titre        TEXT NOT NULL,
  options      TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(options)),
  ordre        INTEGER NOT NULL DEFAULT 0
);
```

### Pourquoi ce découpage

- **`piste` / `execution`** : une piste se recalcule avec d'autres paramètres ou un code corrigé. On garde chaque exécution, échecs compris, au lieu d'écraser la précédente.
- **`execution` comme file d'attente** : le worker prend les lignes `en_attente`. Pas de Redis ni de Celery à installer.
- **`mesure` / `resultat`** : les nombres à trier et comparer entre pistes sont dans de vraies colonnes. Le reste, dont la forme change d'une piste à l'autre, est en JSON.
- **JSON plutôt qu'une table par format** : un nouveau format ne demande pas de migration. Pydantic valide le contenu avant l'écriture.
- **`resultat` / `graphique`** : les mêmes données peuvent s'afficher en carte de chaleur et en barres. Changer un graphe ne relance pas le calcul.

## Formats de résultat

| `format` | Forme de `donnees` | Graphes possibles |
|---|---|---|
| `serie` | `{x: [], series: [{nom, y: []}]}` | barres, courbe, radar |
| `distribution` | `{bornes: [], effectifs: [], observe}` | histogramme avec repère |
| `matrice` | `{lignes: [], colonnes: [], valeurs: [[]]}` | carte de chaleur |
| `points` | `{points: [{x, y, etiquette, groupe}]}` | nuage de points |
| `reseau` | `{noeuds: [], liens: []}` | réseau |
| `tableau` | `{colonnes: [], lignes: [[]]}` | tableau triable |
| `passages` | `{passages: [{texte, sourate, verset, mots: []}]}` | versets surlignés |

Ajouter un format = un schéma Pydantic + un composant React. Ajouter une piste ne demande **aucun code front**.

Stocker des données agrégées : un histogramme de 50 classes, pas 100 000 tirages.

## Écrire une piste

Un fichier par piste, avec une fonction `calculer`. Le worker recharge le fichier dès qu'il change. Le fichier fait foi, `statut` et `conclusion` compris : la base se reconstruit.

```python
# pistes/frequence_qaf.py (version courte)
from backend.formats import Barres, Mesure, Piste, Serie, Sortie

PISTE = Piste(
    titre="Fréquence du qāf par sourate",
    hypothese="Le qāf est plus fréquent dans les sourates qui l'ont en ouverture.",
    famille="frequence",
    origine="litterature",
)

def calculer(corpus, parametres) -> Sortie:
    taux = corpus.taux("ق")              # une valeur par sourate
    return Sortie(
        mesures=[Mesure("taux_sourate_50", taux[50], unite="%")],
        resultats=[
            Serie("taux", x=corpus.sourates, y=taux,
                  graphiques=[Barres(titre="Part du qāf par sourate")]),
        ],
    )
```

- `parametres={"lettre": "ق"}` dans `Piste` crée les champs du formulaire de lancement. La convention est toujours réglable.
- `corpus` (voir `backend/corpus/acces.py`) donne `taux`, `comptes`, `totaux`, `versets`, `mots`, `infos`, `ouvertures` et `avec(convention)`. Les comptages **excluent les lettres d'ouverture** sauf `ouvertures=True`.
- Tout tirage aléatoire passe par `corpus.rng`, sinon la graine enregistrée ne sert à rien.

## Site

| Page | Contenu |
|---|---|
| `/` | Liste des pistes : filtres par famille et statut, tri par mesure, état du dernier calcul. |
| `/pistes/:slug` | Hypothèse, bouton « Lancer », mesures, graphes, historique des exécutions. |
| `/comparer` | Une même mesure sur plusieurs pistes ou exécutions. |
| `/corpus/:sourate` | Texte arabe avec surlignage de lettres, et comptages. |

## Arborescence

```
backend/     api/  worker/  corpus/ (import, comptage)  modeles/ (SQLAlchemy)  formats/ (Pydantic)  migrations/
pistes/      un fichier Python par piste
frontend/    src/pages/  src/graphiques/ (un composant par type)  src/composants/  src/ui/ (shadcn)
tests/       sur une base temporaire
sources/     textes d'origine
data/        hourouf.db, hors git : se reconstruit depuis sources/ et pistes/
```

## Étapes

Les quatre étapes sont faites. Reste à fournir : le fichier de morphologie (voir Sources).

1. **Corpus** : importer les textes. Contrôles : 6 236 versets, 29 sourates à lettres, 78 lettres, 57 qāf dans chacune des sourates 42 et 50 (lettre d'ouverture comprise).
2. **Calcul** : tables, worker, et une piste d'exemple par format.
3. **Site** : liste des pistes, puis page d'une piste avec ses graphes.
4. **Compléments** : comparaison, lecture du corpus, autres lectures (Warsh).

## Sources

- **Texte** : [Tanzil](https://tanzil.net/docs/text_license), CC BY 3.0. Copie à l'identique, avec mention et lien vers tanzil.net.
- **Racines et grammaire** : [Quranic Arabic Corpus](https://corpus.quran.com/download/default.jsp), licence GNU. Le formulaire demande une adresse e-mail : téléchargement à faire par l'utilisateur, puis placer `quranic-corpus-morphology-0.4.txt` dans `sources/qac/` et lancer `make corpus`. Sans lui, `racine`, `lemme` et `categorie` restent vides.
- **Autres lectures** : [KFGQPC](https://github.com/ibnhazm/KFGQPC) (Warsh, Qālūn...). Aucune licence indiquée : à vérifier avant toute publication. `sources/kfgqpc/` est donc hors git.

## Règles pour Claude

- Tout chiffre affiché ou cité vient d'un calcul enregistré en base, jamais de mémoire.
- Ne jamais modifier le texte source : les conventions s'appliquent au moment du comptage.
- Exclure les lettres d'ouverture des comptages qui testent un lien avec elles, sinon le résultat est biaisé.
- Un calcul relancé crée une nouvelle `execution`.
