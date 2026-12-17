"""add todo position"""

import sqlalchemy as sa
from alembic import op

revision = "c30c835435e6"
down_revision = "10a6910d9901"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Add the column, allowing empty values, because existing todos have none yet.
    with op.batch_alter_table("todo") as batch_op:
        batch_op.add_column(sa.Column("position", sa.Integer(), nullable=True))

    # 2. Number the existing todos from oldest to newest, the order they had before.
    op.execute(
        """
        UPDATE todo SET position = numbered.position
        FROM (
            SELECT id, row_number() OVER (ORDER BY created_at, id) AS position
            FROM todo
        ) AS numbered
        WHERE todo.id = numbered.id
        """
    )

    # 3. Every todo has a position now, so make it required.
    with op.batch_alter_table("todo") as batch_op:
        batch_op.alter_column("position", nullable=False)


def downgrade() -> None:
    with op.batch_alter_table("todo") as batch_op:
        batch_op.drop_column("position")
