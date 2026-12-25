"""wards and beds, billing, caregiver grants

Revision ID: 0006
Revises: 0005
"""
import sqlalchemy as sa

from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def link(name: str, target: str, ondelete: str = "CASCADE", unique: bool = False):
    return sa.Column(name, sa.Integer(), sa.ForeignKey(target, ondelete=ondelete), nullable=False, unique=unique)


def key():
    return sa.Column("id", sa.Integer(), primary_key=True)


def text(name: str, length: int, **kw):
    return sa.Column(name, sa.String(length), nullable=False, **kw)


def number(name: str):
    return sa.Column(name, sa.Integer(), nullable=False)


def when(name: str, nullable: bool = False):
    return sa.Column(name, sa.DateTime(timezone=True), nullable=nullable)


def index(table: str, *columns: str) -> None:
    for column in columns:
        op.create_index(f"ix_{table}_{column}", table, [column])


def upgrade() -> None:
    op.create_table("wards", key(), text("name", 80, unique=True), number("daily_rate"))
    op.create_table("beds", key(), link("ward_id", "wards.id"), text("label", 20, unique=True))
    index("beds", "ward_id")
    op.create_table(
        "admissions", key(), link("appointment_id", "appointments.id", unique=True),
        link("patient_id", "patients.id"), link("bed_id", "beds.id", "RESTRICT"), when("admitted_at"),
        when("discharged_at", True),
    )
    index("admissions", "patient_id", "bed_id")
    for name, column in (("uq_bed_occupied", "bed_id"), ("uq_patient_admitted", "patient_id")):
        op.create_index(name, "admissions", [column], unique=True,
                        postgresql_where=sa.text("discharged_at is null"))
    op.create_table(
        "invoices", key(), link("appointment_id", "appointments.id", unique=True), text("status", 10),
        when("created_at"), when("issued_at", True), when("paid_at", True),
        sa.CheckConstraint("status in ('draft','issued','paid')", name="ck_invoice_status"),
    )
    op.create_table(
        "invoice_lines", key(), link("invoice_id", "invoices.id"), text("source", 40), text("code", 40),
        text("description", 200), number("quantity"), number("unit_price"),
        sa.CheckConstraint("quantity > 0 and unit_price >= 0", name="ck_line_amounts"),
    )
    index("invoice_lines", "invoice_id")
    op.create_table(
        "care_grants", key(), link("patient_id", "patients.id"), link("caregiver_id", "users.id"),
        sa.Column("scopes", sa.JSON(), nullable=False), when("created_at"), when("expires_at"),
        when("revoked_at", True),
    )
    index("care_grants", "patient_id", "caregiver_id")


def downgrade() -> None:
    for table in ("care_grants", "invoice_lines", "invoices", "admissions", "beds", "wards"):
        op.drop_table(table)
