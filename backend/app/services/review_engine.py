from datetime import datetime, timezone
from typing import Dict, Any, Optional, List, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.finding import Finding
from app.models.workflow import Review
from app.models.user import AuditLog
from app.models.compliance import Control, Framework

VALID_REVIEW_ACTIONS = {"APPROVE", "REJECT", "MODIFY", "MARK_REVIEWED"}
ACTION_TO_DECISION = {
    "APPROVE": "APPROVED",
    "REJECT": "REJECTED",
    "MODIFY": "MODIFIED",
    "MARK_REVIEWED": "REVIEWED",
}
VALID_FINDING_STATUSES = {"PASS", "PARTIAL", "FAIL", "INSUFFICIENT_EVIDENCE", "NOT_APPLICABLE"}
VALID_SEVERITY_LEVELS = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}


def validate_reviewer_action(action: str) -> str:
    """Validates and normalizes human reviewer action."""
    act = (action or "").upper()
    if act not in VALID_REVIEW_ACTIONS:
        raise ValueError(f"Invalid review action '{action}'. Must be one of: {sorted(list(VALID_REVIEW_ACTIONS))}")
    return act


def process_finding_review(
    db: Session,
    finding_id: int,
    action: str,
    comments: Optional[str] = None,
    reviewer_id: Optional[int] = None,
    status_override: Optional[str] = None,
    severity_override: Optional[str] = None,
    risk_score_override: Optional[int] = None,
) -> Tuple[Finding, Review, AuditLog]:
    """
    Executes a formal human-in-the-loop attestation action on an AI compliance finding.
    Enforces mandatory justifications for REJECT and MODIFY, handles auditor overrides,
    persists an immutable Review log, and updates the immutable AuditLog.
    """
    act = validate_reviewer_action(action)

    finding = db.query(Finding).filter(Finding.id == finding_id).first()
    if not finding:
        raise ValueError(f"Finding #{finding_id} not found.")

    # Validate mandatory reviewer justification for REJECT and MODIFY
    clean_comments = (comments or "").strip()
    if act in ("REJECT", "MODIFY") and len(clean_comments) < 5:
        raise ValueError(f"Action '{act}' requires a detailed justification comment (minimum 5 characters).")

    # Capture previous state for audit record
    previous_state = {
        "decision": finding.reviewer_decision,
        "status": finding.status,
        "severity": finding.severity,
        "risk_score": finding.risk_score,
    }

    override_details = []

    # Handle MODIFY overrides
    if act == "MODIFY":
        if status_override:
            st = status_override.upper()
            if st not in VALID_FINDING_STATUSES:
                raise ValueError(f"Invalid status override '{status_override}'. Must be one of {sorted(list(VALID_FINDING_STATUSES))}")
            override_details.append(f"Status changed from {finding.status} to {st}")
            finding.status = st

        if severity_override:
            sev = severity_override.upper()
            if sev not in VALID_SEVERITY_LEVELS:
                raise ValueError(f"Invalid severity override '{severity_override}'. Must be one of {sorted(list(VALID_SEVERITY_LEVELS))}")
            override_details.append(f"Severity changed from {finding.severity} to {sev}")
            finding.severity = sev

        if risk_score_override is not None:
            if not (0 <= risk_score_override <= 100):
                raise ValueError(f"Risk score override must be an integer between 0 and 100, received {risk_score_override}.")
            override_details.append(f"Risk score changed from {finding.risk_score} to {risk_score_override}")
            finding.risk_score = risk_score_override

    # Update finding decision and reviewer comments
    new_decision = ACTION_TO_DECISION[act]
    finding.reviewer_decision = new_decision
    finding.reviewer_comments = clean_comments if clean_comments else None

    # Create immutable Review record
    review = Review(
        finding_id=finding.id,
        reviewer_id=reviewer_id,
        action=act,
        comments=clean_comments if clean_comments else None,
    )
    db.add(review)

    # Reviewer display label
    reviewer_name = "Compliance Reviewer"

    # Compose rich audit log details
    override_str = f" Overrides: [{'; '.join(override_details)}]." if override_details else ""
    audit_text = (
        f"Finding #{finding.id} ({finding.control.control_id if finding.control else 'CTRL'}) attested as {new_decision} "
        f"by {reviewer_name}. Previous decision: {previous_state['decision']}. "
        f"Comments: '{clean_comments if clean_comments else 'None'}'.{override_str}"
    )

    audit = AuditLog(
        user_id=reviewer_id,
        entity_type="FINDING",
        entity_id=str(finding.id),
        action=f"REVIEW_{act}",
        details=audit_text,
    )
    db.add(audit)

    db.commit()
    db.refresh(finding)
    db.refresh(review)
    db.refresh(audit)

    return finding, review, audit


def get_finding_review_history(db: Session, finding_id: int) -> List[Dict[str, Any]]:
    """Fetches full chronological review history and auditor comments for a finding."""
    reviews = (
        db.query(Review)
        .filter(Review.finding_id == finding_id)
        .order_by(Review.created_at.asc())
        .all()
    )

    history = []
    for r in reviews:
        reviewer_name = "Compliance Reviewer"
        reviewer_role = "compliance_officer"

        history.append({
            "id": r.id,
            "finding_id": r.finding_id,
            "action": r.action,
            "decision": ACTION_TO_DECISION.get(r.action, r.action),
            "comments": r.comments,
            "reviewer_id": r.reviewer_id,
            "reviewer_name": reviewer_name,
            "reviewer_role": reviewer_role,
            "created_at": r.created_at.isoformat(),
        })

    return history


def get_review_queue_findings(
    db: Session,
    decision: Optional[str] = "PENDING",
    document_id: Optional[int] = None,
    framework_code: Optional[str] = None,
) -> List[Finding]:
    """Retrieves compliance findings for the human review queue with multi-criteria filtering."""
    query = db.query(Finding)

    if decision and decision.upper() != "ALL":
        query = query.filter(Finding.reviewer_decision == decision.upper())

    if document_id:
        query = query.filter(Finding.document_id == document_id)

    if framework_code:
        query = query.join(Finding.control).join(Control.framework).filter(Framework.code == framework_code)

    return query.order_by(desc(Finding.created_at)).all()
