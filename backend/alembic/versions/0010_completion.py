"""registers, scribe, research library, simulated monitors, video visits and reminders

Revision ID: 0010
Revises: 0009
"""
import sqlalchemy as sa

from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None

TABLES = ("call_signals", "monitor_sessions", "library_sources", "scribe_notes", "case_events", "cases")


def id_column() -> sa.Column:
    return sa.Column("id", sa.Integer(), primary_key=True)


def ref(name: str, target: str, ondelete: str = "CASCADE", nullable: bool = False) -> sa.Column:
    return sa.Column(name, sa.Integer(), sa.ForeignKey(target, ondelete=ondelete), nullable=nullable)


def at(name: str, nullable: bool = False) -> sa.Column:
    return sa.Column(name, sa.DateTime(timezone=True), nullable=nullable)


def words(name: str, length: int | None = None) -> sa.Column:
    return sa.Column(name, sa.String(length) if length else sa.Text(), nullable=False)


def purposes(values: str) -> None:
    op.drop_constraint("ck_consent_purpose", "consents")
    op.create_check_constraint("ck_consent_purpose", "consents", f"purpose in ({values})")


def upgrade() -> None:
    op.add_column("appointments", at("reminded_at", nullable=True))
    purposes("'records','handover','ai','scribe'")
    op.create_table("cases", id_column(), words("kind", 30), words("status", 20),
                    ref("patient_id", "patients.id", nullable=True), ref("created_by", "users.id", "SET NULL", True),
                    sa.Column("data", sa.JSON(), nullable=False), at("created_at"))
    op.create_table("case_events", id_column(), ref("case_id", "cases.id"),
                    ref("actor_id", "users.id", "SET NULL", True), words("status", 20), words("note", 500),
                    at("at"))
    op.create_table("scribe_notes", id_column(), ref("appointment_id", "appointments.id"), words("transcript"),
                    words("notes"), words("patient_summary"), words("origin", 10), words("status", 10),
                    at("created_at"), sa.UniqueConstraint("appointment_id"),
                    sa.CheckConstraint("status in ('draft','approved')", name="ck_scribe_status"))
    op.create_table("library_sources", id_column(), words("title", 200), words("publisher", 200), words("url", 500),
                    words("licence", 120), words("status", 10), sa.Column("chunks", sa.JSON(), nullable=False),
                    ref("added_by", "users.id", "SET NULL", True), at("created_at"),
                    sa.CheckConstraint("status in ('pending','approved','withdrawn')", name="ck_source_status"))
    op.create_table("monitor_sessions", id_column(), ref("admission_id", "admissions.id"), words("device", 20),
                    sa.Column("seed", sa.Integer(), nullable=False), at("started_at"), at("stopped_at", True))
    op.create_index("uq_monitor_open", "monitor_sessions", ["admission_id", "device"], unique=True,
                    postgresql_where=sa.text("stopped_at is null"))
    op.create_table("call_signals", id_column(), ref("appointment_id", "appointments.id"), words("sender", 10),
                    words("kind", 10), words("payload"), at("at"))
    for table, column in [("cases", "kind"), ("cases", "patient_id"), ("cases", "created_by"),
                          ("case_events", "case_id"), ("case_events", "actor_id"),
                          ("library_sources", "added_by"), ("monitor_sessions", "admission_id"),
                          ("call_signals", "appointment_id")]:
        op.create_index(f"ix_{table}_{column}", table, [column])


def downgrade() -> None:
    for table in TABLES:
        op.drop_table(table)
    purposes("'records','handover','ai'")
    op.drop_column("appointments", "reminded_at")
