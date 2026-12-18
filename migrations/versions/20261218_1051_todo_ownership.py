"""todo ownership"""

import sqlalchemy as sa
from alembic import op

revision = "c332150197c0"
down_revision = "937b618ad3a9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 0. Existing todos will go to the first user, so there must be one.
    connection = op.get_bind()
    # scalar() reads the answer straight away. An unread result keeps the table open,
    # and SQLite would then refuse to rebuild it below.
    has_todos = connection.scalar(sa.text("SELECT EXISTS (SELECT 1 FROM todo)"))
    has_users = connection.scalar(sa.text("SELECT EXISTS (SELECT 1 FROM users)"))
    if has_todos and not has_users:
        raise RuntimeError(
            "Existing todos need an owner, but nobody has signed up yet. "
            "Sign up with POST /auth/signup, then run this migration again."
        )

    # 1. Add the column, allowing empty values, because existing todos have none yet.
    with op.batch_alter_table("todo", schema=None) as batch_op:
        batch_op.add_column(sa.Column("owner_id", sa.String(), nullable=True))
        batch_op.create_foreign_key("todo_owner_id_fkey", "users", ["owner_id"], ["id"])

    # 2. Give every existing todo to the first user who signed up.
    op.execute(
        """
        UPDATE todo SET owner_id = (
            SELECT id FROM users ORDER BY created_at, id LIMIT 1
        )
        """
    )

    # 3. Make the column required, because every todo now has an owner.
    with op.batch_alter_table("todo", schema=None) as batch_op:
        batch_op.alter_column("owner_id", nullable=False)
        # Every list of todos is for one owner, so find them quickly.
        batch_op.create_index(batch_op.f("ix_todo_owner_id"), ["owner_id"])


def downgrade() -> None:
    with op.batch_alter_table("todo", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_todo_owner_id"))
        batch_op.drop_constraint("todo_owner_id_fkey", type_="foreignkey")
        batch_op.drop_column("owner_id")
