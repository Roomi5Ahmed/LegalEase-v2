import uuid
from datetime import datetime, date

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Date,
    Enum as SAEnum,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class DocumentSession(Base):
    __tablename__ = "document_sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=True)  # reserved for auth — always None in v2.0
    session_token = Column(String(64), nullable=False, index=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    document_type = Column(String(50), nullable=False)
    jurisdiction = Column(String(100), nullable=False)
    document_name = Column(String(255), nullable=False)
    raw_text = Column(Text, nullable=False)
    fairness_score = Column(Integer, nullable=True)
    fairness_grade = Column(String(1), nullable=True)
    status = Column(String(20), nullable=False, default="processing")
    purged_at = Column(DateTime, nullable=True)


class ClauseFlag(Base):
    __tablename__ = "clause_flags"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("document_sessions.id"), nullable=False)
    clause_text = Column(Text, nullable=False)
    clause_ref = Column(String(50), nullable=True)
    flag_type = Column(String(50), nullable=False)
    severity = Column(String(20), nullable=False)
    plain_english = Column(Text, nullable=False)
    jurisdiction_void = Column(Boolean, nullable=False, default=False)
    counter_clause = Column(Text, nullable=True)
    user_accepted = Column(Boolean, nullable=False, default=False)

    session = relationship("DocumentSession")
    cost_items = relationship("CostItem", back_populates="flag")
    feedback = relationship("FlagFeedback", back_populates="flag")


class CostItem(Base):
    __tablename__ = "cost_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("document_sessions.id"), nullable=False)
    flag_id = Column(UUID(as_uuid=True), ForeignKey("clause_flags.id"), nullable=False)
    penalty_type = Column(String(50), nullable=False)
    amount = Column(Float, nullable=False)
    currency = Column(String(3), nullable=False, default="USD")
    trigger_condition = Column(Text, nullable=False)
    worst_case_multiplier = Column(Float, nullable=False, default=1.0)

    session = relationship("DocumentSession")
    flag = relationship("ClauseFlag", back_populates="cost_items")


class FlagFeedback(Base):
    __tablename__ = "flag_feedback"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    flag_id = Column(UUID(as_uuid=True), ForeignKey("clause_flags.id"), nullable=False)
    session_id = Column(UUID(as_uuid=True), ForeignKey("document_sessions.id"), nullable=False)
    rating = Column(Integer, nullable=False)
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    flag = relationship("ClauseFlag", back_populates="feedback")
    session = relationship("DocumentSession")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("document_sessions.id"), nullable=True)
    event_type = Column(String(50), nullable=False)
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow)
    event_data = Column(JSON, nullable=True)

    session = relationship("DocumentSession")


class RateLimit(Base):
    __tablename__ = "rate_limits"

    session_token = Column(String(64), primary_key=True)
    audit_count_today = Column(Integer, nullable=False, default=0)
    last_reset = Column(Date, nullable=False, default=date.today)
