"""SQLAlchemy ORM models for User and ScanRecord."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    scans: Mapped[list[ScanRecord]] = relationship(
        "ScanRecord", back_populates="user", cascade="all, delete-orphan"
    )


class ScanRecord(Base):
    __tablename__ = "scan_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    image_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    image_url: Mapped[str] = mapped_column(String(512), nullable=False)
    heatmap_url: Mapped[str] = mapped_column(String(512), nullable=False)

    predicted_disease: Mapped[str] = mapped_column(String(120), nullable=False)
    top_confidence: Mapped[float] = mapped_column(Float, nullable=False)
    top_confidence_percent: Mapped[float] = mapped_column(Float, nullable=False)
    low_confidence_warning: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    top_3_predictions_json: Mapped[str] = mapped_column(Text, nullable=False)
    symptoms_json: Mapped[str] = mapped_column(Text, nullable=False)
    treatment_plan_json: Mapped[str] = mapped_column(Text, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, index=True)

    user: Mapped[User] = relationship("User", back_populates="scans")
