from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

json_type = JSON().with_variant(JSONB(), "postgresql")


class Tenant(Base):
    __tablename__ = "tenants"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(100))
    slug: Mapped[str] = mapped_column(String(80), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class User(Base):
    __tablename__ = "users"
    __table_args__ = (Index("ix_users_tenant_id", "tenant_id"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id", ondelete="RESTRICT"))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Widget(Base):
    __tablename__ = "widgets"
    __table_args__ = (
        UniqueConstraint("id", "tenant_id", name="uq_widgets_id_tenant"),
        CheckConstraint("kind IN ('signup', 'contact')", name="ck_widgets_kind"),
        Index("ix_widgets_tenant_created", "tenant_id", "created_at", "id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    public_id: Mapped[UUID] = mapped_column(default=uuid4, unique=True)
    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id", ondelete="RESTRICT"))
    kind: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(String(1000), default="")
    button_text: Mapped[str] = mapped_column(String(60), default="Enviar")
    fields: Mapped[list[dict]] = mapped_column(json_type)
    display_options: Mapped[dict] = mapped_column(json_type)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Submission(Base):
    """Persistence foundation; the public submission API belongs to stage 3."""

    __tablename__ = "submissions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["widget_id", "tenant_id"],
            ["widgets.id", "widgets.tenant_id"],
            name="fk_submissions_widget_tenant",
            ondelete="RESTRICT",
        ),
        UniqueConstraint("id", "tenant_id", name="uq_submissions_id_tenant"),
        UniqueConstraint("widget_id", "idempotency_key", name="uq_submissions_widget_key"),
        Index("ix_submissions_tenant_widget_created", "tenant_id", "widget_id", "created_at", "id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id", ondelete="RESTRICT"))
    widget_id: Mapped[UUID] = mapped_column()
    data: Mapped[dict] = mapped_column(json_type)
    geo: Mapped[dict | None] = mapped_column(json_type, nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    request_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Job(Base):
    """Schema only; dispatching, retries and alerts will be implemented in stage 4."""

    __tablename__ = "jobs"
    __table_args__ = (
        ForeignKeyConstraint(
            ["submission_id", "tenant_id"],
            ["submissions.id", "submissions.tenant_id"],
            name="fk_jobs_submission_tenant",
            ondelete="RESTRICT",
        ),
        UniqueConstraint("submission_id", "kind", name="uq_jobs_submission_kind"),
        CheckConstraint(
            "status IN ('pending', 'running', 'succeeded', 'failed')", name="ck_jobs_status"
        ),
        CheckConstraint("attempts >= 0 AND max_attempts > 0", name="ck_jobs_attempts"),
        Index("ix_jobs_status_available", "status", "available_at"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id", ondelete="RESTRICT"))
    submission_id: Mapped[UUID] = mapped_column()
    kind: Mapped[str] = mapped_column(String(40), default="confirmation_email")
    status: Mapped[str] = mapped_column(String(20), default="pending", server_default="pending")
    attempts: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    max_attempts: Mapped[int] = mapped_column(Integer, default=3, server_default="3")
    available_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
