"""staff roles

Revision ID: 0003
Revises: 0002
"""
import sqlalchemy as sa

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

BEFORE = "role in ('patient','doctor','admin')"
AFTER = ("role in ('patient','doctor','admin','nurse','receptionist','lab_technician','pharmacist',"
         "'billing_officer','operations_manager','caregiver')")


def upgrade() -> None:
    op.drop_constraint("ck_user_role", "users")
    op.alter_column("users", "role", type_=sa.String(20))
    op.create_check_constraint("ck_user_role", "users", AFTER)


def downgrade() -> None:
    op.execute(f"delete from users where not ({BEFORE})")
    op.drop_constraint("ck_user_role", "users")
    op.alter_column("users", "role", type_=sa.String(10))
    op.create_check_constraint("ck_user_role", "users", BEFORE)
