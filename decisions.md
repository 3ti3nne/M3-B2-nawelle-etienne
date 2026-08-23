# Decisions — Binôme Nawelle Polin × Etienne Roubaud (M3-B2 Acerox)

> Document à compléter à 2 pendant la phase sync (15 min avant de coder).
> Servira de référence pendant la phase async + RDV vendredi.

## 1. Source choisie pour l'ingestion

> Quelle source intégrez-vous en M3-B2 ? Argumentez en 3 lignes max.

**Choix** : `capteurs_iot.csv` (CSV ~51k lignes)

**Argument** :
- beaucoup plus de données dans le .csv
- données plus pertinentes
- couvre tous les sites
- pas de problème de RGPD
- plus de données en temps réel

## 2. Modèle de stockage choisi

> Item du brief : *choix du modèle de stockage* (cf. grille « Stockage &
> échelle » → `grille_decision_stockage.md`). Vous ingérez dans une **base
> SQLite** plutôt que de garder un simple fichier : pourquoi ? Situez-vous vs
> **CSV** (échange avec un humain) et **Parquet** (donnée qui circule entre
> traitements). 3 lignes max.

**Choix** : ☑ BDD relationnelle (SQLite)

**Argument** :
- Pourquoi une base plutôt qu'un simple fichier (CSV / Parquet) : parce qu'une base de données nous permet d'inclure des index d'unicité,
- du typage strict, et de bien structurer nos données
- Pourquoi SQLite suffit ici (et pas PostgreSQL tout de suite) : parce qu'on a un petit volume de données et pas de relations
- Quand on aurait choisi autre chose (document/NoSQL, fichier append-only) : un plus gros volume, données semi structurées ou non structurées

## 3. Stratégie de gestion des doublons

> Comment gérez-vous les doublons à l'ingestion ? `INSERT OR IGNORE` SQL,
> upsert applicatif, dédup pandas avant insertion ?

**Choix** : insert or ignore

**Argument** : une base de données est plus rapide qu'un filtrage pandas, on préfère ignore les doublons car upsert sur une erreur/bug est dangereux

## 5. Stratégie de tests

> Quels 3 tests minimum allez-vous écrire ?

1. Migration appliquée → la table existe : ...
2. Ingestion d'un fichier valide → N lignes insérées sans doublon : ...
3. Ingestion fichier malformé → exception claire, BDD inchangée : ...

## 6. Convention binôme

- Driver / Navigator switch toutes les **30 min** : ☑ oui, sur les tâches 1 à 4 en sync
- Tous les commits significatifs ont `Co-authored-by:` : ☑ oui, via `git mob` (voir `.git-coauthors`)
- Branche perso ou main partagée : main partagée en sync (mob programming, tâches 1 à 4) ; branche nominative `nawelle` pour la finalisation async (tâches 5 à 8), mergée dans `main` après relecture

## 7. Conformité au contrat de données

> Confrontez votre livraison à `ressources/contrat_donnees_modele.md`. Pour
> chaque clause de qualité **honorée** : laquelle, comment, et **où** dans le
> code. (Documenté ici — c'est ce que vous montrez au RDV vendredi.)

| Clause du contrat | Honorée ? | Comment / où dans le code |
|---|---|---|
| Unicité respectée (ingestion idempotente) | ✅ | `UniqueConstraint("timestamp", "sensor_id")` dans `src/models.py` (`MesuresIoT`) + vérification applicative des couples déjà présents avant insertion dans `src/ingest_capteurs_iot.py::ingest_capteurs_iot`. Relancer l'ingestion insère 0 ligne (`tests/test_ingest.py::test_ingest_is_idempotent`). |
| Manquants traités explicitement | ✅ | `vibration_mms` est `nullable=True` (le capteur peut être muet) et converti en `None` explicitement (`pd.isna(...)` dans `ingest_capteurs_iot.py`) plutôt que d'être bouché arbitrairement. `temperature_c`/`debit_uh` restent `nullable=False`, conformément au contrat. |
| Capteur défaillant Roubaix L3 : repéré + décision tracée (écarter / marquer / aval) *(option A)* | ✅ | Écarté en bloc à l'ingestion : `SENSOR_DEFAILLANT = "SROU-L3-T01"` et `_ecarter_capteur_defaillant()` dans `src/ingest_capteurs_iot.py`. |
| `ouvrier_id` hashé ou retiré, jamais en clair *(option B)* | s.o. | Option B (ERP) non retenue — pas d'`ouvrier_id` dans notre périmètre. |
| Types conformes (DateTime, numériques typés) | ✅ | `timestamp` en `DateTime`, `temperature_c`/`vibration_mms`/`debit_uh` en `Float`, `line_id` en `Integer` dans `src/models.py` ; typage appliqué dès la lecture pandas (`parse_dates`, cast `float`/`int`) dans `ingest_capteurs_iot.py`. |

---

*Décisions tracées par le binôme Nawelle Polin × Etienne Roubaud — 24/07/2026.*
