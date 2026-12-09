"""add organization ownership to users"""

from datetime import datetime, timezone
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "deee0a84e541"
down_revision: Union[str, Sequence[str], None] = "8e21d27cfe55"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    connection = op.get_bind()
    inspector = sa.inspect(connection)

    organization = connection.execute(
        sa.text(
            "SELECT id FROM organizations "
            "WHERE name = :name"
        ),
        {"name": "NexOps Demo Organization"},
    ).fetchone()

    if organization is None:
        connection.execute(
            sa.text(
                "INSERT INTO organizations (name, description, created_at) "
                "VALUES (:name, NULL, :created_at)"
            ),
            {
                "name": "NexOps Demo Organization",
                "created_at": datetime.now(timezone.utc),
            },
        )
        organization = connection.execute(
            sa.text(
                "SELECT id FROM organizations WHERE name = :name"
            ),
            {"name": "NexOps Demo Organization"},
        ).fetchone()

    columns = {
        column["name"]
        for column in inspector.get_columns("users")
    }

    with op.batch_alter_table("users") as batch_op:
        if "organization_id" not in columns:
            batch_op.add_column(
                sa.Column("organization_id", sa.Integer(), nullable=True)
            )

        batch_op.create_foreign_key(
            "fk_users_organization_id_organizations",
            "organizations",
            ["organization_id"],
            ["id"],
        )

    inspector = sa.inspect(connection)
    indexes = {
        index["name"]
        for index in inspector.get_indexes("users")
    }

    if "ix_users_organization_id" not in indexes:
        op.create_index(
            "ix_users_organization_id",
            "users",
            ["organization_id"],
        )

    connection.execute(
        sa.text(
            "UPDATE users SET organization_id = :org_id "
            "WHERE organization_id IS NULL"
        ),
        {"org_id": organization[0]},
    )


def downgrade() -> None:
    op.drop_index("ix_users_organization_id", table_name="users")

    with op.batch_alter_table("users", recreate="always") as batch_op:
        batch_op.drop_constraint(
            "fk_users_organization_id_organizations",
            type_="foreignkey",
        )
        batch_op.drop_column("organization_id")
