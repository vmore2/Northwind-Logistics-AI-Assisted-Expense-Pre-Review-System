"""SQLAlchemy ORM models — the persistent state of the system."""

from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Float, Text, DateTime, Boolean, ForeignKey, JSON,
)
from sqlalchemy.orm import relationship

from app.database import Base


def _utcnow():
    return datetime.now(timezone.utc)


class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, autoincrement=True)
    employee_id = Column(String(20), unique=True, nullable=False, index=True)
    name = Column(String(100), nullable=False)
    grade = Column(Integer, nullable=False)
    title = Column(String(200), nullable=False)
    department = Column(String(100), nullable=False)
    manager_id = Column(String(20), nullable=True)
    home_base = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=_utcnow)

    submissions = relationship("Submission", back_populates="employee", cascade="all, delete-orphan")


class Submission(Base):
    __tablename__ = "submissions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    trip_purpose = Column(Text, nullable=False)
    trip_dates = Column(String(50), nullable=False)
    status = Column(String(20), default="pending")  # pending | reviewing | completed
    total_amount = Column(Float, default=0.0)
    created_at = Column(DateTime, default=_utcnow)
    reviewed_at = Column(DateTime, nullable=True)

    employee = relationship("Employee", back_populates="submissions")
    line_items = relationship("LineItem", back_populates="submission", cascade="all, delete-orphan")


class LineItem(Base):
    __tablename__ = "line_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    submission_id = Column(Integer, ForeignKey("submissions.id"), nullable=False)

    # ── Receipt data ──────────────────────────────────────────────────────
    receipt_filename = Column(String(255), nullable=False)
    original_format = Column(String(10), nullable=False)  # pdf | jpg | png | txt
    category = Column(String(50), nullable=True)  # meal_breakfast | meal_lunch | meal_dinner | lodging | flight | ground_transport | conference | other
    vendor = Column(String(200), nullable=True)
    date = Column(String(20), nullable=True)
    amount = Column(Float, nullable=True)
    description = Column(Text, nullable=True)
    extracted_data = Column(JSON, nullable=True)  # full extraction result

    # ── Verdict ───────────────────────────────────────────────────────────
    verdict = Column(String(20), nullable=True)  # compliant | flagged | rejected | needs_review
    confidence = Column(String(10), nullable=True)  # high | medium | low
    reasoning = Column(Text, nullable=True)
    policy_citations = Column(JSON, nullable=True)  # [{doc_id, section, quoted_text}]

    # ── Override ──────────────────────────────────────────────────────────
    is_overridden = Column(Boolean, default=False)
    override_verdict = Column(String(20), nullable=True)
    override_comment = Column(Text, nullable=True)
    override_by = Column(String(100), nullable=True)
    override_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=_utcnow)

    submission = relationship("Submission", back_populates="line_items")
    audit_logs = relationship("AuditLog", back_populates="line_item", cascade="all, delete-orphan")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    line_item_id = Column(Integer, ForeignKey("line_items.id"), nullable=False)
    action = Column(String(50), nullable=False)  # override | re-review | comment
    old_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)
    comment = Column(Text, nullable=True)
    user = Column(String(100), nullable=True)
    timestamp = Column(DateTime, default=_utcnow)

    line_item = relationship("LineItem", back_populates="audit_logs")
