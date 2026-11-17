"""Persistență SQLAlchemy; schema este creată explicit prin Alembic."""

import secrets
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import JSON, ForeignKey, String, UniqueConstraint, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


def uid() -> str:
    return secrets.token_hex(16)


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    email: Mapped[str] = mapped_column(String, unique=True)
    password_hash: Mapped[str] = mapped_column(String)
    created_at: Mapped[str] = mapped_column(default=now)


class AuthSession(Base):
    __tablename__ = "auth_sessions"
    token_hash: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    csrf: Mapped[str]
    expires_at: Mapped[int]


class ProfileRecord(Base):
    __tablename__ = "profiles"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    data: Mapped[dict] = mapped_column(JSON)
    revision: Mapped[int] = mapped_column(default=1)


class ExerciseRecord(Base):
    __tablename__ = "exercises"
    id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    catalog_version: Mapped[str]
    data: Mapped[dict] = mapped_column(JSON)


class RunRecord(Base):
    __tablename__ = "runs"
    id: Mapped[str] = mapped_column(primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[str] = mapped_column(default=now)
    profile: Mapped[dict] = mapped_column(JSON)
    results: Mapped[list] = mapped_column(JSON)


class PlanRecord(Base):
    __tablename__ = "plans"
    __table_args__ = (UniqueConstraint("user_id", "run_id", "algorithm"),)
    id: Mapped[str] = mapped_column(primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id", ondelete="CASCADE"))
    algorithm: Mapped[str]
    name: Mapped[str]
    created_at: Mapped[str] = mapped_column(default=now)
    snapshot: Mapped[dict] = mapped_column(JSON)


class ProgressRecord(Base):
    __tablename__ = "progress"
    id: Mapped[str] = mapped_column(primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    performed_on: Mapped[str]
    data: Mapped[dict] = mapped_column(JSON)


class TrainingProgram(Base):
    __tablename__ = "training_programs"
    id: Mapped[str] = mapped_column(primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    plan_id: Mapped[str | None] = mapped_column(ForeignKey("plans.id", ondelete="SET NULL"))
    name: Mapped[str]
    starts_on: Mapped[str]
    profile: Mapped[dict] = mapped_column(JSON)
    current_version: Mapped[int] = mapped_column(default=1)
    created_at: Mapped[str] = mapped_column(default=now)


class ActiveProgram(Base):
    __tablename__ = "active_programs"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    program_id: Mapped[str] = mapped_column(ForeignKey("training_programs.id", ondelete="CASCADE"))


class ProgramVersion(Base):
    __tablename__ = "program_versions"
    __table_args__ = (UniqueConstraint("program_id", "number"),)
    id: Mapped[str] = mapped_column(primary_key=True, default=uid)
    program_id: Mapped[str] = mapped_column(ForeignKey("training_programs.id", ondelete="CASCADE"))
    number: Mapped[int]
    weeks: Mapped[list] = mapped_column(JSON)
    reason: Mapped[str]
    created_at: Mapped[str] = mapped_column(default=now)


class WorkoutLog(Base):
    __tablename__ = "workout_logs"
    __table_args__ = (UniqueConstraint("program_id", "week", "weekday"),)
    id: Mapped[str] = mapped_column(primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    program_id: Mapped[str] = mapped_column(ForeignKey("training_programs.id", ondelete="CASCADE"))
    version_id: Mapped[str] = mapped_column(ForeignKey("program_versions.id"))
    progress_id: Mapped[str] = mapped_column(ForeignKey("progress.id", ondelete="CASCADE"), unique=True)
    week: Mapped[int]
    weekday: Mapped[int]
    snapshot: Mapped[dict] = mapped_column(JSON)
    data: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[str] = mapped_column(default=now)


class WeeklyReview(Base):
    __tablename__ = "weekly_reviews"
    __table_args__ = (UniqueConstraint("program_id", "week"),)
    id: Mapped[str] = mapped_column(primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    program_id: Mapped[str] = mapped_column(ForeignKey("training_programs.id", ondelete="CASCADE"))
    week: Mapped[int]
    data: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[str] = mapped_column(default=now)


class AdaptationProposal(Base):
    __tablename__ = "adaptation_proposals"
    id: Mapped[str] = mapped_column(primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    program_id: Mapped[str] = mapped_column(ForeignKey("training_programs.id", ondelete="CASCADE"))
    base_version: Mapped[int]
    profile_fingerprint: Mapped[str]
    evidence_fingerprint: Mapped[str | None]
    effective_week: Mapped[int]
    weeks: Mapped[list] = mapped_column(JSON)
    changes: Mapped[list] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(default="pending")
    created_at: Mapped[str] = mapped_column(default=now)


def database(url: str):
    if url.startswith("sqlite:///"):
        filename = url.removeprefix("sqlite:///")
        if filename != ":memory:":
            Path(filename).parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(url, connect_args={"check_same_thread": False} if url.startswith("sqlite") else {})

    if url.startswith("sqlite"):

        @event.listens_for(engine, "connect")
        def sqlite_pragmas(connection, _):
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA busy_timeout=5000")
            cursor.close()

    return engine, sessionmaker(engine, expire_on_commit=False)
