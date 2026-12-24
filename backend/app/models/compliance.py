from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from app.core.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class Framework(Base):
    __tablename__ = "frameworks"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, index=True, nullable=False)  # NIST_CSF_2_0, DPDP_ACT_2023, ISO_27001
    name = Column(String(255), nullable=False)
    version = Column(String(50), default="1.0", nullable=False)
    description = Column(Text, nullable=True)
    category = Column(String(100), default="Cybersecurity & Privacy", nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    # Relationships
    controls = relationship("Control", back_populates="framework", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="framework")


class Control(Base):
    __tablename__ = "controls"

    id = Column(Integer, primary_key=True, index=True)
    framework_id = Column(Integer, ForeignKey("frameworks.id", ondelete="CASCADE"), nullable=False)
    control_id = Column(String(50), index=True, nullable=False)  # e.g., GV.OC-01, DPDP-SEC-4
    title = Column(String(255), nullable=False)
    category = Column(String(100), nullable=False)  # e.g., GOVERN, IDENTIFY, DATA_PRINCIPAL_RIGHTS
    subcategory = Column(String(100), nullable=True)
    description = Column(Text, nullable=False)
    guidance = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    # Relationships
    framework = relationship("Framework", back_populates="controls")
    requirements = relationship("Requirement", back_populates="control", cascade="all, delete-orphan")
    findings = relationship("Finding", back_populates="control", cascade="all, delete-orphan")


class Requirement(Base):
    __tablename__ = "requirements"

    id = Column(Integer, primary_key=True, index=True)
    control_id = Column(Integer, ForeignKey("controls.id", ondelete="CASCADE"), nullable=False)
    req_code = Column(String(50), nullable=False)  # e.g., GV.OC-01.REQ-1
    text = Column(Text, nullable=False)
    mandatory = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    # Relationships
    control = relationship("Control", back_populates="requirements")
