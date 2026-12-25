"""doctor orders, laboratory and pharmacy

Revision ID: 0005
Revises: 0004
"""
import sqlalchemy as sa

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def link(name: str, target: str, ondelete: str = "CASCADE", nullable: bool = False, unique: bool = False):
    return sa.Column(name, sa.Integer(), sa.ForeignKey(target, ondelete=ondelete), nullable=nullable, unique=unique)


def key():
    return sa.Column("id", sa.Integer(), primary_key=True)


def text(name: str, length: int | None = None, **kw):
    return sa.Column(name, sa.String(length) if length else sa.Text(), nullable=kw.pop("nullable", False), **kw)


def when(name: str, nullable: bool = False):
    return sa.Column(name, sa.DateTime(timezone=True), nullable=nullable)


def index(table: str, *columns: str) -> None:
    for column in columns:
        op.create_index(f"ix_{table}_{column}", table, [column])


def upgrade() -> None:
    op.create_table(
        "lab_orders", key(), link("appointment_id", "appointments.id"), text("test_code", 30), text("note", 300),
        text("status", 10), text("sample_code", 20, nullable=True, unique=True),
        sa.Column("results", sa.JSON(), nullable=False), text("comment", 500), when("ordered_at"),
        link("collected_by", "users.id", "SET NULL", nullable=True), when("collected_at", True),
        link("entered_by", "users.id", "SET NULL", nullable=True), when("entered_at", True),
        link("verified_by", "users.id", "SET NULL", nullable=True), when("verified_at", True),
        sa.CheckConstraint("status in ('ordered','collected','entered','verified','cancelled')", name="ck_lab_status"),
    )
    index("lab_orders", "appointment_id", "collected_by", "entered_by", "verified_by")
    op.create_table(
        "referrals", key(), link("appointment_id", "appointments.id"), link("department_id", "departments.id"),
        text("reason", 500), when("created_at"),
    )
    index("referrals", "appointment_id", "department_id")
    op.create_table(
        "discharges", key(), link("appointment_id", "appointments.id", unique=True), text("summary"), text("advice"),
        when("created_at"),
    )
    op.create_table("medicines", key(), text("name", 160, unique=True), text("unit", 20))
    op.create_table(
        "batches", key(), link("medicine_id", "medicines.id"), text("batch_no", 40),
        sa.Column("expires_on", sa.Date(), nullable=False), sa.Column("quantity", sa.Integer(), nullable=False),
        sa.CheckConstraint("quantity >= 0", name="ck_batch_quantity"),
        sa.UniqueConstraint("medicine_id", "batch_no"),
    )
    index("batches", "medicine_id")
    op.create_table(
        "dispensations", key(), link("prescription_id", "prescriptions.id"), link("batch_id", "batches.id", "RESTRICT"),
        sa.Column("quantity", sa.Integer(), nullable=False), sa.Column("name_differed", sa.Boolean(), nullable=False),
        sa.Column("completes", sa.Boolean(), nullable=False),
        link("pharmacist_id", "users.id", "SET NULL", nullable=True), when("at"),
        sa.CheckConstraint("quantity > 0", name="ck_dispensed_quantity"),
    )
    index("dispensations", "prescription_id", "batch_id", "pharmacist_id")


def downgrade() -> None:
    for table in ("dispensations", "batches", "medicines", "discharges", "referrals", "lab_orders"):
        op.drop_table(table)
