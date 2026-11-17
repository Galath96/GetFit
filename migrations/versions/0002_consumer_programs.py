"""Eight-week programs, immutable versions, exercise logs and accepted adaptations."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "training_programs",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("plan_id", sa.String(), sa.ForeignKey("plans.id", ondelete="SET NULL"), nullable=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("starts_on", sa.String(), nullable=False),
        sa.Column("profile", sa.JSON(), nullable=False),
        sa.Column("current_version", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
    )
    op.create_index("ix_training_programs_user_id", "training_programs", ["user_id"])
    op.create_table(
        "active_programs",
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column(
            "program_id",
            sa.String(),
            sa.ForeignKey("training_programs.id", ondelete="CASCADE"),
            nullable=False,
        ),
    )
    op.create_table(
        "program_versions",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column(
            "program_id",
            sa.String(),
            sa.ForeignKey("training_programs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("weeks", sa.JSON(), nullable=False),
        sa.Column("reason", sa.String(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.UniqueConstraint("program_id", "number"),
    )
    op.create_table(
        "workout_logs",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "program_id",
            sa.String(),
            sa.ForeignKey("training_programs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("version_id", sa.String(), sa.ForeignKey("program_versions.id"), nullable=False),
        sa.Column(
            "progress_id",
            sa.String(),
            sa.ForeignKey("progress.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("week", sa.Integer(), nullable=False),
        sa.Column("weekday", sa.Integer(), nullable=False),
        sa.Column("snapshot", sa.JSON(), nullable=False),
        sa.Column("data", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.UniqueConstraint("program_id", "week", "weekday"),
    )
    op.create_index("ix_workout_logs_user_id", "workout_logs", ["user_id"])
    op.create_table(
        "weekly_reviews",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "program_id",
            sa.String(),
            sa.ForeignKey("training_programs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("week", sa.Integer(), nullable=False),
        sa.Column("data", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.UniqueConstraint("program_id", "week"),
    )
    op.create_table(
        "adaptation_proposals",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "program_id",
            sa.String(),
            sa.ForeignKey("training_programs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("profile_fingerprint", sa.String(), nullable=False),
        sa.Column("evidence_fingerprint", sa.String(), nullable=True),
        sa.Column("base_version", sa.Integer(), nullable=False),
        sa.Column("effective_week", sa.Integer(), nullable=False),
        sa.Column("weeks", sa.JSON(), nullable=False),
        sa.Column("changes", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
    )
    op.create_index("ix_adaptation_proposals_user_id", "adaptation_proposals", ["user_id"])


def downgrade():
    for name in (
        "adaptation_proposals",
        "weekly_reviews",
        "workout_logs",
        "active_programs",
        "program_versions",
        "training_programs",
    ):
        op.drop_table(name)
