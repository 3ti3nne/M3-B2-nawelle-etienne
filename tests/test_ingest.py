from __future__ import annotations

import pytest
from sqlalchemy.orm import sessionmaker

from src import ingest_capteurs_iot
from src.models import MesuresIoT

VALID_CSV = """timestamp,site,line_id,sensor_id,temperature_c,vibration_mms,debit_uh
2026-04-14T08:00:00,Lyon,1,SLYO-L1-T01,78.0,5.2,101.0
2026-04-14T08:00:00,Lyon,1,SLYO-L1-T01,78.0,5.2,101.0
2026-04-14T08:10:00,Lyon,1,SLYO-L1-T02,79.5,,99.0
2026-04-14T09:00:00,Roubaix,3,SROU-L3-T01,150.0,12.0,90.0
"""

MALFORMED_CSV = """timestamp,site,line_id,temperature_c,vibration_mms,debit_uh
2026-04-14T08:00:00,Lyon,1,78.0,5.2,101.0
"""


@pytest.fixture
def patched_ingest(monkeypatch, tmp_path, tmp_engine):
    csv_path = tmp_path / "capteurs_iot.csv"
    csv_path.write_text(VALID_CSV)
    Session = sessionmaker(bind=tmp_engine, expire_on_commit=False, autoflush=False)
    monkeypatch.setattr(ingest_capteurs_iot, "CAPTEURS_IOT_CSV", csv_path)
    monkeypatch.setattr(ingest_capteurs_iot, "get_session", Session)
    return Session


def test_ingest_valid_file_inserts_rows_without_duplicates(patched_ingest):
    Session = patched_ingest

    inserted = ingest_capteurs_iot.ingest_capteurs_iot()

    session = Session()
    rows = session.query(MesuresIoT).all()
    session.close()

    assert inserted == 2
    assert len(rows) == 2
    assert {r.sensor_id for r in rows} == {"SLYO-L1-T01", "SLYO-L1-T02"}


def test_ingest_is_idempotent(patched_ingest):
    ingest_capteurs_iot.ingest_capteurs_iot()

    second_run = ingest_capteurs_iot.ingest_capteurs_iot()

    assert second_run == 0


def test_ingest_malformed_file_raises_and_leaves_db_unchanged(monkeypatch, tmp_path, tmp_engine):
    csv_path = tmp_path / "capteurs_iot_malformed.csv"
    csv_path.write_text(MALFORMED_CSV)
    Session = sessionmaker(bind=tmp_engine, expire_on_commit=False, autoflush=False)
    monkeypatch.setattr(ingest_capteurs_iot, "CAPTEURS_IOT_CSV", csv_path)
    monkeypatch.setattr(ingest_capteurs_iot, "get_session", Session)

    with pytest.raises(Exception):
        ingest_capteurs_iot.ingest_capteurs_iot()

    session = Session()
    count = session.query(MesuresIoT).count()
    session.close()

    assert count == 0
