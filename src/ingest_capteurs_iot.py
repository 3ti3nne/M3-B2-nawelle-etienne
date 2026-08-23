"""src/ingest_capteurs_iot.py — ingestion idempotente des mesures capteurs IoT.

Source : data/capteurs_iot.csv (~51k lignes).
Cible  : table `mesures_iot` (cf. ressources/contrat_donnees_modele.md, option A).
"""
from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from src.db import get_session
from src.models import MesuresIoT

logger = logging.getLogger(__name__)

CAPTEURS_IOT_CSV: Path = Path(__file__).parent.parent / "data" / "capteurs_iot.csv"

# Capteur Roubaix L3 connu défaillant (ressources/fiche_modele_acerox.md) :
# température hors plage (140-160°C) et vibration figée à 12.0. Décision
# tracée dans decisions.md : ce capteur est considéré défaillant et ses
# mesures sont écartées en bloc à l'ingestion.
SENSOR_DEFAILLANT = "SROU-L3-T01"


def _ecarter_capteur_defaillant(df: pd.DataFrame) -> pd.DataFrame:
    """Écarte toutes les mesures du capteur Roubaix L3 défaillant."""
    return df[df["sensor_id"] != SENSOR_DEFAILLANT]


def ingest_capteurs_iot() -> int:
    """Charge les mesures IoT depuis le CSV vers la table `mesures_iot`.

    Idempotent : une mesure déjà en base (même `timestamp` + `sensor_id`)
    n'est jamais réinsérée. Retourne le nombre de lignes effectivement insérées.
    """
    df = pd.read_csv(CAPTEURS_IOT_CSV, parse_dates=["timestamp"])

    df = df.drop_duplicates(subset=["timestamp", "sensor_id"])

    df = _ecarter_capteur_defaillant(df)

    session = get_session()
    try:
        existing = set(session.query(MesuresIoT.timestamp, MesuresIoT.sensor_id).all())

        nouvelles = [
            MesuresIoT(
                timestamp=row.timestamp.to_pydatetime(),
                site=row.site,
                line_id=int(row.line_id),
                sensor_id=row.sensor_id,
                temperature_c=float(row.temperature_c),
                vibration_mms=None if pd.isna(row.vibration_mms) else float(row.vibration_mms),
                debit_uh=float(row.debit_uh),
            )
            for row in df.itertuples(index=False)
            if (row.timestamp.to_pydatetime(), row.sensor_id) not in existing
        ]

        session.add_all(nouvelles)
        session.commit()
    finally:
        session.close()

    return len(nouvelles)


def main() -> None:
    n = ingest_capteurs_iot()
    logger.info("Ingestion capteurs IoT : %d mesure(s) insérée(s) (idempotent — relancer ne duplique pas).", n)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
