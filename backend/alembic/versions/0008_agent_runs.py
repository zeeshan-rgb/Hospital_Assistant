"""agent run records

Revision ID: 0008
Revises: 0007
"""
import sqlalchemy as sa

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "agent_runs", sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("agent", sa.String(20), nullable=False), sa.Column("tool", sa.String(30)),
        sa.Column("outcome", sa.String(20), nullable=False), sa.Column("latency_ms", sa.Integer(), nullable=False),
        sa.Column("model", sa.String(80), nullable=False), sa.Column("prompt_version", sa.String(12), nullable=False),
        sa.Column("prompt_tokens", sa.Integer(), nullable=False),
        sa.Column("completion_tokens", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_agent_runs_created_at", "agent_runs", ["created_at"])


def downgrade() -> None:
    op.drop_table("agent_runs")
