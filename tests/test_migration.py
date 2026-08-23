from __future__ import annotations

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

ALEMBIC_INI = Path(__file__).parent.parent / "alembic.ini"


@pytest.fixture
def alembic_config(tmp_path):
    db_path = tmp_path / "test_migration.db"
    cfg = Config(str(ALEMBIC_INI))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db_path}")
    return cfg, db_path


def _table_names(db_path: Path) -> set[str]:
    engine = create_engine(f"sqlite:///{db_path}", future=True)
    names = set(inspect(engine).get_table_names())
    engine.dispose()
    return names


def test_upgrade_head_creates_mesures_iot_table(alembic_config):
    cfg, db_path = alembic_config

    command.upgrade(cfg, "head")

    assert {"produits", "mesures_iot"} <= _table_names(db_path)


def test_downgrade_removes_mesures_iot_but_keeps_produits(alembic_config):
    cfg, db_path = alembic_config
    command.upgrade(cfg, "head")

    command.downgrade(cfg, "-1")

    tables = _table_names(db_path)
    assert "mesures_iot" not in tables
    assert "produits" in tables


def test_upgrade_after_downgrade_restores_mesures_iot(alembic_config):
    cfg, db_path = alembic_config
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "-1")

    command.upgrade(cfg, "head")

    assert "mesures_iot" in _table_names(db_path)
