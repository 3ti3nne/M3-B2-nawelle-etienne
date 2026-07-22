"""mesures_iot table — ingestion capteurs IoT

Revision ID: 0002
Revises: 0001
Create Date: 2026-07-22 00:00:00.000000
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Crée la table `mesures_iot` (contrat de données, option A)."""
    op.create_table(
        "mesures_iot",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("timestamp", sa.DateTime(), nullable=False),
        sa.Column("site", sa.String(50), nullable=False),
        sa.Column("line_id", sa.Integer(), nullable=False),
        sa.Column("sensor_id", sa.String(30), nullable=False),
        sa.Column("temperature_c", sa.Float(), nullable=False),
        sa.Column("vibration_mms", sa.Float(), nullable=True),
        sa.Column("debit_uh", sa.Float(), nullable=False),
        sa.UniqueConstraint("timestamp", "sensor_id", name="uq_mesures_iot_timestamp_sensor"),
    )
    op.create_index("ix_mesures_iot_timestamp", "mesures_iot", ["timestamp"])
    op.create_index("ix_mesures_iot_sensor_id", "mesures_iot", ["sensor_id"])


def downgrade() -> None:
    """Supprime la table `mesures_iot`."""
    op.drop_index("ix_mesures_iot_sensor_id", table_name="mesures_iot")
    op.drop_index("ix_mesures_iot_timestamp", table_name="mesures_iot")
    op.drop_table("mesures_iot")
