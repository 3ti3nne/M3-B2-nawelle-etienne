# M3-B2 — Pipeline Acerox (ingestion capteurs IoT + migration Alembic)

Binôme Nawelle Polin × Etienne Roubaud. Suite de M3-B1 : la pipeline Acerox
existante (référentiel `produits`) est enrichie d'une nouvelle source —
**capteurs IoT** (`data/capteurs_iot.csv`) — via un script d'ingestion
idempotent et une migration Alembic réversible. Choix de la source et
arbitrages détaillés dans [`decisions.md`](./decisions.md).

## Architecture

```mermaid
flowchart LR
    prod["data/produits.csv"] --> pipe["src/pipeline_existante.py"]
    csv["data/capteurs_iot.csv"] --> ing["src/ingest_capteurs_iot.py<br/>(pandas : dédup, typage,<br/>capteur défaillant écarté)"]

    mig1["migration 0001<br/>table produits"] --> mig2["migration 0002<br/>table mesures_iot"]
    mig2 -. schéma requis avant ingestion .-> ing

    pipe --> db[("data/acerox.db<br/>SQLite")]
    ing --> db

    db --> model["Prédicteur NC Acerox<br/>(placeholder, hors-scope M3-B2)"]
```

## Démarrage (3 commandes)

```bash
python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
alembic upgrade head && python -m src.pipeline_existante && python -m src.ingest_capteurs_iot
pytest -v
```

La première commande installe l'environnement. La deuxième reconstruit
`data/acerox.db` de zéro : schéma via Alembic (`produits` + `mesures_iot`),
puis peuplement des deux sources. La troisième vérifie la non-régression
et la nouvelle ingestion (8 tests). `data/acerox.db` n'est pas commitée
(`.gitignore`) — elle est toujours reconstruite depuis les CSV versionnés.

## Rollback

```bash
alembic downgrade -1
```

Ramène le schéma à l'état d'avant la migration `0002_mesures_iot` (la table
`mesures_iot` est supprimée, `produits` reste intacte) — vérifié par
`tests/test_migration.py`. Utile dans deux cas : la migration s'avère
**buguée** une fois en base (colonne mal typée, contrainte manquante) et
doit être retravaillée avant un nouveau `upgrade head` ; ou un
**déploiement doit être annulé** (rollback applicatif complet incluant le
schéma, pas seulement le code). Dans les deux cas, `downgrade -1` seul ne
suffit pas à restaurer des données déjà perdues — la table est simplement
recréée vide au prochain `upgrade head`, puis repeuplée par
`python -m src.ingest_capteurs_iot` (idempotent, donc sûr à relancer).

## Tests

```bash
pytest -v
```

- `tests/test_pipeline_initial.py` — non-régression sur la pipeline
  existante (`produits`).
- `tests/test_ingest.py` — ingestion d'un fichier valide (N lignes sans
  doublon), idempotence (relancer n'insère rien), fichier malformé (colonne
  manquante) rejeté sans toucher la BDD.
- `tests/test_migration.py` — `upgrade head` crée `mesures_iot`,
  `downgrade -1` la retire sans toucher `produits`, un nouvel `upgrade head`
  la restaure.

## Préparation M5

Le script d'ingestion tourne aujourd'hui en local, à la demande. En M5,
l'orchestration passera à un ordonnanceur (Airflow ou Prefect) qui
planifiera `ingest_capteurs_iot` en batch régulier plutôt qu'un lancement
manuel, avec alerting si une ingestion échoue. SQLite restera trop limité
pour des accès concurrents (orchestrateur + modèle qui lit en continu) —
le passage à un SGBD réseau (PostgreSQL) est prévu à ce moment-là, pas
avant. La logique de dédup/typage de `ingest_capteurs_iot.py` est déjà
isolée dans une fonction pure (`ingest_capteurs_iot()`) et devrait pouvoir
être réutilisée telle quelle comme tâche dans le futur DAG.

## Conventions

- Python 3.11+, type hints sur les signatures publiques, pas de `print`
  (`logging`), `pathlib.Path` pour les chemins.
- Commits binôme via `git mob` (`Co-authored-by:`, cf. `.git-coauthors`).
- Tâches 1 à 4 (mercredi sync) en mob programming sur `main` ; finalisation
  async (tests, migration, README, tag) sur branche nominative avant merge.

## Ressources

- [`ressources/`](./ressources/) — 5 mini-cours d'appui (SQLAlchemy,
  Alembic, ingestion idempotente, tests, pair-coding).
- [`ressources/fiche_modele_acerox.md`](./ressources/fiche_modele_acerox.md)
  — le modèle consommateur (Prédicteur NC).
- [`ressources/contrat_donnees_modele.md`](./ressources/contrat_donnees_modele.md)
  — le contrat de données que la table `mesures_iot` honore.

## Extension optionnelle — impact de la prépa sur la métrique

```bash
python -m src.score
```

Compare le F1 du modèle figé `models/baseline_anomalie.joblib` sur
`data/capteurs_test_brut.csv` traité naïvement vs traité par
`src.score.nettoyer()`. Non commencée à ce stade (priorité aux livrables
obligatoires) — voir le TODO dans `src/score.py`.
