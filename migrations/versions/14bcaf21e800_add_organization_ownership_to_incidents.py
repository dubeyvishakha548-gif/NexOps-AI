from alembic import op
import sqlalchemy as sa

revision = "14bcaf21e800"
down_revision = "deee0a84e541"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("incidents") as batch_op:
        batch_op.add_column(
            sa.Column("organization_id", sa.Integer(), nullable=True)
        )
        batch_op.create_index(
            "ix_incidents_organization_id",
            ["organization_id"],
            unique=False,
        )
        batch_op.create_foreign_key(
            "fk_incidents_organization_id_organizations",
            "organizations",
            ["organization_id"],
            ["id"],
        )

    op.execute(
        sa.text(
            "UPDATE incidents SET organization_id = 1 "
            "WHERE organization_id IS NULL"
        )
    )


def downgrade() -> None:
    with op.batch_alter_table("incidents") as batch_op:
        batch_op.drop_constraint(
            "fk_incidents_organization_id_organizations",
            type_="foreignkey",
        )
        batch_op.drop_index("ix_incidents_organization_id")
        batch_op.drop_column("organization_id")
