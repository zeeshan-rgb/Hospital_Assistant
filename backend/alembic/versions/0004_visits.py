"""visits, their events and nursing observations

Revision ID: 0004
Revises: 0003
"""
import sqlalchemy as sa

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def link(name: str, target: str, ondelete: str = "CASCADE", nullable: bool = False, unique: bool = False):
    return sa.Column(name, sa.Integer(), sa.ForeignKey(target, ondelete=ondelete), nullable=nullable, unique=unique)


def key():
    return sa.Column("id", sa.Integer(), primary_key=True)


def when(name: str):
    return sa.Column(name, sa.DateTime(timezone=True), nullable=False)


def upgrade() -> None:
    op.create_table(
        "visits", key(),
        link("appointment_id", "appointments.id", unique=True), link("department_id", "departments.id"),
        sa.Column("day", sa.Date(), nullable=False), sa.Column("token", sa.Integer(), nullable=False),
        sa.Column("stage", sa.String(20), nullable=False), when("checked_in_at"),
        sa.UniqueConstraint("day", "department_id", "token", name="uq_visit_token"),
        sa.CheckConstraint("stage in ('checked_in','intake','waiting','consultation','done','left')",
                           name="ck_visit_stage"),
    )
    op.create_index("ix_visits_department_id", "visits", ["department_id"])
    op.create_table(
        "visit_events", key(), link("visit_id", "visits.id"),
        sa.Column("from_stage", sa.String(20), nullable=False), sa.Column("to_stage", sa.String(20), nullable=False),
        link("actor_id", "users.id", "SET NULL", nullable=True), when("at"),
    )
    op.create_index("ix_visit_events_visit_id", "visit_events", ["visit_id"])
    op.create_index("ix_visit_events_actor_id", "visit_events", ["actor_id"])
    op.create_table(
        "observations", key(), link("visit_id", "visits.id"),
        link("author_id", "users.id", "SET NULL", nullable=True),
        link("replaces_id", "observations.id", nullable=True, unique=True),
        sa.Column("systolic", sa.Integer()), sa.Column("diastolic", sa.Integer()), sa.Column("pulse", sa.Integer()),
        sa.Column("temperature_c", sa.Float()), sa.Column("spo2", sa.Integer()), sa.Column("weight_kg", sa.Float()),
        sa.Column("height_cm", sa.Float()), sa.Column("note", sa.String(500), nullable=False), when("created_at"),
    )
    op.create_index("ix_observations_visit_id", "observations", ["visit_id"])
    op.create_index("ix_observations_author_id", "observations", ["author_id"])


def downgrade() -> None:
    for table in ("observations", "visit_events", "visits"):
        op.drop_table(table)
