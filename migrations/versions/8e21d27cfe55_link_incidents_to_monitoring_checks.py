"""link incidents to monitoring checks

Revision ID: 8e21d27cfe55
Revises: 0d4cea6f2d85
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '8e21d27cfe55'
down_revision: Union[str, Sequence[str], None] = '0d4cea6f2d85'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("incidents") as batch_op:
        batch_op.add_column(
            sa.Column("monitoring_check_id", sa.Integer(), nullable=True)
        )
        batch_op.create_foreign_key(
            "fk_incidents_monitoring_check_id",
            "monitoring_checks",
            ["monitoring_check_id"],
            ["id"],
        )
        batch_op.create_index(
            "ix_incidents_monitoring_check_id",
            ["monitoring_check_id"],
            unique=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("incidents") as batch_op:
        batch_op.drop_index("ix_incidents_monitoring_check_id")
        batch_op.drop_constraint(
            "fk_incidents_monitoring_check_id",
            type_="foreignkey",
        )
        batch_op.drop_column("monitoring_check_id")
