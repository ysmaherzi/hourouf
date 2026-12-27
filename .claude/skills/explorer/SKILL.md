---
name: explorer
description: Un tour de recherche sur les lettres d'ouverture - lire la dernière exploration, chercher une hypothèse, écrire une propriété dans features/, relancer l'exploration et conclure. À utiliser quand l'utilisateur demande d'explorer, de chercher une liaison ou de proposer des propriétés.
---

# Un tour de recherche

1. **Inventaire.** Lire les fichiers de `features/`, y compris `_proposed/` et `_rejected/`.
2. **Hypothèse.** Chercher dans la littérature (recherche web) ou proposer un mécanisme.
   `origin="literature"` exige une source réellement lue, citée dans `rationale`.
3. **Écrire `features/<slug>.py` avant tout calcul sur l'idée.** `rationale` dit pourquoi la
   propriété serait liée aux ouvertures. Peu de colonnes : chacune durcit la correction.
4. **Soumettre le fichier à l'utilisateur**, puis attendre son accord.
5. **Calculer.** `.venv/bin/python -m backend.launch explore seed=1`, le worker étant actif
   (`make worker`). Lire les mesures et le résultat `links` dans la base.
6. **Conclure** avec la p corrigée, le nombre de tests et le numéro d'exécution.

## Interdits

- Écrire une variante d'une propriété parce qu'elle était presque significative.
- Supprimer une propriété parce qu'elle n'a rien donné : elle doit rester dans la correction.
- Changer `min_letters`, la convention ou la graine jusqu'à obtenir un résultat.
- Présenter la « p seule » comme une preuve.

« Rien trouvé » est une conclusion valable. Rappeler alors ce que l'outil peut voir : la piste
`explore_check` donne la taille d'effet détectable selon la taille du groupe.
