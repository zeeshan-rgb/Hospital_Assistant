"""consultation drafts, follow-up date, AI-drafting consent

Revision ID: 0002
Revises: 0001
"""
import sqlalchemy as sa

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "consultation_drafts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("appointment_id", sa.Integer(), sa.ForeignKey("appointments.id", ondelete="CASCADE"),
                  nullable=False, unique=True),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("patient_summary", sa.Text(), nullable=False),
        sa.Column("origin", sa.String(10), nullable=False),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("origin in ('template','ai','doctor')", name="ck_draft_origin"),
        sa.CheckConstraint("status in ('draft','approved')", name="ck_draft_status"),
    )
    op.add_column("consultations", sa.Column("follow_up_on", sa.Date()))
    op.drop_constraint("ck_consent_purpose", "consents")
    op.create_check_constraint("ck_consent_purpose", "consents", "purpose in ('records','handover','ai')")


def downgrade() -> None:
    op.execute("delete from consents where purpose = 'ai'")
    op.drop_constraint("ck_consent_purpose", "consents")
    op.create_check_constraint("ck_consent_purpose", "consents", "purpose in ('records','handover')")
    op.drop_column("consultations", "follow_up_on")
    op.drop_table("consultation_drafts")
