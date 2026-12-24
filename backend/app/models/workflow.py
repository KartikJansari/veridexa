from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Date
from sqlalchemy.orm import relationship
from app.core.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class RemediationTask(Base):
    __tablename__ = "remediation_tasks"

    id = Column(Integer, primary_key=True, index=True)
    finding_id = Column(Integer, ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    problem_statement = Column(Text, nullable=False)
    recommended_action = Column(Text, nullable=False)
    implementation_steps = Column(Text, nullable=False)  # JSON or multi-step text
    expected_outcome = Column(Text, nullable=False)
    priority = Column(String(50), default="MEDIUM", nullable=False, index=True)  # LOW, MEDIUM, HIGH, CRITICAL
    status = Column(String(50), default="OPEN", nullable=False, index=True)  # OPEN, IN_PROGRESS, COMPLETED, VERIFIED
    assigned_to = Column(String(255), nullable=True)
    due_date = Column(Date, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    finding = relationship("Finding", back_populates="remediation_tasks")


class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    finding_id = Column(Integer, ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewer_id = Column(Integer, nullable=True)
    action = Column(String(50), nullable=False, index=True)  # APPROVE, REJECT, MODIFY, MARK_REVIEWED
    comments = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False, index=True)

    # Relationships
    finding = relationship("Finding", back_populates="reviews")


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    framework_id = Column(Integer, ForeignKey("frameworks.id", ondelete="CASCADE"), nullable=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True, index=True)
    report_type = Column(String(50), default="EXECUTIVE_AUDIT", nullable=False)  # EXECUTIVE_AUDIT, FRAMEWORK_SPECIFIC, DETAILED_EVIDENCE
    status = Column(String(50), default="COMPLETED", nullable=False)  # GENERATING, COMPLETED, FAILED
    file_path = Column(String(500), nullable=True)
    summary = Column(Text, nullable=True)
    compliance_score = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False, index=True)

    # Relationships
    framework = relationship("Framework", back_populates="reports")
    document = relationship("Document")
