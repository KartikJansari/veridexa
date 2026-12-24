from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, Text
from app.core.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=True)
    entity_type = Column(String(100), nullable=False, index=True)  # FINDING, DOCUMENT, CONTROL, TASK
    entity_id = Column(String(100), nullable=True)
    action = Column(String(100), nullable=False, index=True)  # CREATE, APPROVE, REJECT, MODIFY, UPLOAD
    details = Column(Text, nullable=True)
    ip_address = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False, index=True)
