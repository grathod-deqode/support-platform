"""add database id counters

Revision ID: 1e5892155712
Revises: 4f4178087b95
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "1e5892155712"
down_revision: Union[str, Sequence[str], None] = "4f4178087b95"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "id_counters",
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("value", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("name"),
    )

    op.execute(
        sa.text(
            """
            INSERT INTO id_counters (name, value)
            SELECT
                'refund_proposal',
                COALESCE(
                    MAX(CAST(SUBSTRING(proposal_id FROM 3) AS INTEGER)),
                    0
                )
            FROM refund_proposals
            WHERE proposal_id ~ '^RP[0-9]+$'
            """
        )
    )


def downgrade() -> None:
    op.drop_table("id_counters")
