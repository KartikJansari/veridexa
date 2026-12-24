from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class Finding(Base):
    __tablename__ = "findings"

    id = Column(Integer, primary_key=True, index=True)
    control_id = Column(Integer, ForeignKey("controls.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    status = Column(String(50), nullable=False, index=True)  # PASS, PARTIAL, FAIL, INSUFFICIENT_EVIDENCE, NOT_APPLICABLE
    severity = Column(String(50), nullable=False, index=True)  # LOW, MEDIUM, HIGH, CRITICAL
    risk_score = Column(Integer, default=0, nullable=False, index=True)  # 0 to 100
    confidence = Column(Float, default=0.0, nullable=False)  # 0.0 to 1.0
    explanation = Column(Text, nullable=False)
    missing_requirements = Column(Text, nullable=True)  # Comma-separated or JSON string
    recommendation = Column(Text, nullable=False)
    reviewer_decision = Column(String(50), default="PENDING", nullable=False, index=True)  # PENDING, APPROVED, REJECTED, MODIFIED, REVIEWED
    reviewer_comments = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False, index=True)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    control = relationship("Control", back_populates="findings")
    document = relationship("Document", back_populates="findings")
    evidence_items = relationship("Evidence", back_populates="finding", cascade="all, delete-orphan")
    risk_assessment = relationship("RiskAssessment", back_populates="finding", uselist=False, cascade="all, delete-orphan")
    remediation_tasks = relationship("RemediationTask", back_populates="finding", cascade="all, delete-orphan")
    reviews = relationship("Review", back_populates="finding", cascade="all, delete-orphan")


class Evidence(Base):
    __tablename__ = "evidence"

    id = Column(Integer, primary_key=True, index=True)
    finding_id = Column(Integer, ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    page_number = Column(Integer, nullable=True)
    section = Column(String(255), nullable=True)
    snippet = Column(Text, nullable=False)
    confidence = Column(Float, default=0.0, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    # Relationships
    finding = relationship("Finding", back_populates="evidence_items")
    document = relationship("Document", back_populates="evidence_items")


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id = Column(Integer, primary_key=True, index=True)
    finding_id = Column(Integer, ForeignKey("findings.id", ondelete="CASCADE"), unique=True, nullable=False)
    likelihood = Column(Integer, default=1, nullable=False)  # 1 to 5
    impact = Column(Integer, default=1, nullable=False)  # 1 to 5
    control_gap = Column(Float, default=0.0, nullable=False)  # 0.0 to 1.0
    confidence = Column(Float, default=0.0, nullable=False)  # 0.0 to 1.0
    calculated_score = Column(Integer, default=0, nullable=False)  # 0 to 100
    classification = Column(String(50), nullable=False)  # LOW, MEDIUM, HIGH, CRITICAL
    rationale = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    # Relationships
    finding = relationship("Finding", back_populates="risk_assessment")
