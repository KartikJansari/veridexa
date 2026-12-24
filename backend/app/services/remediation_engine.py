from datetime import datetime, date, timedelta, timezone
from typing import Dict, Any, Optional, List, Tuple
from sqlalchemy.orm import Session

from app.models.finding import Finding
from app.models.workflow import RemediationTask
from app.models.user import AuditLog
from app.services.ai_provider import generate_structured_json, resolve_provider


# Standard Remediation SLA Deadlines (days) by Priority
SLA_DAYS_BY_PRIORITY = {
    "CRITICAL": 7,
    "HIGH": 14,
    "MEDIUM": 30,
    "LOW": 60,
}

# Role Assignment Mapping based on Control Categories
ROLE_BY_CATEGORY = {
    "PROTECT": "Security Engineering Lead",
    "ACCESS": "Identity & Access Management (IAM) Team",
    "CRYPTO": "Data Security & Cryptography Team",
    "BREACH": "Incident Response & SOC Lead",
    "INCIDENT": "Cyber Incident Response Team (CIRT)",
    "GOVERN": "Governance, Risk & Compliance (GRC) Manager",
    "SUPPLY": "Vendor Risk Management Lead",
    "PRIVACY": "Data Protection Officer (DPO)",
    "CONSENT": "Privacy Engineering Team",
    "DETECT": "Security Operations Center (SOC) Lead",
    "RECOVER": "Disaster Recovery & Business Continuity Manager",
}


def calculate_sla_due_date(priority: str) -> date:
    """Calculates target resolution date based on priority SLA."""
    p = (priority or "MEDIUM").upper()
    days = SLA_DAYS_BY_PRIORITY.get(p, 30)
    return date.today() + timedelta(days=days)


def derive_role_assignee(category: str, control_id: str) -> str:
    """Determines appropriate engineering or compliance role assignee."""
    cat = (category or "").upper()
    cid = (control_id or "").upper()

    if "DPDP" in cid or "PRIVACY" in cat:
        return "Data Protection Officer (DPO)"
    if "PR.AA" in cid or "ACCESS" in cat:
        return "IAM & Cloud Security Lead"
    if "PR.DS" in cid or "CRYPTO" in cat:
        return "Data Security Architect"
    if "GV.SC" in cid or "SUPPLY" in cat:
        return "Third-Party Risk Manager"
    if "RS" in cid or "BREACH" in cat:
        return "Incident Response Commander"

    for key, role in ROLE_BY_CATEGORY.items():
        if key in cat:
            return role

    return "Compliance Operations Team"


def _generate_template_remediation_plan(finding: Finding) -> Dict[str, Any]:
    """
    Deterministic template fallback generating prescriptive remediation runbook content
    tailored to control category, missing requirements, and risk severity.
    """
    ctrl = finding.control
    cid = ctrl.control_id if ctrl else "CTRL"
    ctitle = ctrl.title if ctrl else finding.title
    cat = ctrl.category if ctrl else "General"
    status = (finding.status or "OPEN").upper()
    priority = (finding.severity or "MEDIUM").upper()

    # Determine Title
    title = f"Remediate {cid}: Implement Verified Controls for {ctitle}"

    # Determine Problem Statement
    if status == "FAIL":
        problem = (
            f"Policy or operational procedures for {cid} ({ctitle}) contain explicit contradictions "
            f"or prohibited non-compliant practices. Immediate technical remediation is mandatory."
        )
    elif status == "INSUFFICIENT_EVIDENCE":
        problem = (
            f"No verifiable documentary evidence or operating procedures were identified for {cid} ({ctitle}). "
            f"The organization is exposed to regulatory non-compliance and unmonitored risk."
        )
    else:  # PARTIAL
        gaps = finding.missing_requirements or "specific operational sub-requirements"
        problem = (
            f"Partial implementation identified for {cid} ({ctitle}). "
            f"Specific statutory gaps remain unaddressed: {gaps}."
        )

    # Determine Recommended Action
    if "ACCESS" in cat or "PR.AA" in cid:
        rec_action = (
            f"Enforce mandatory phishing-resistant Multi-Factor Authentication (MFA) across all administrative "
            f"endpoints, production cloud consoles, and privileged bastion hosts with automated session timeouts."
        )
        steps = (
            "1. Architecture Review: Audit all cloud IAM policies, SSH gateways, and IdP configurations.\n"
            "2. Policy Enforcement: Configure Conditional Access or FIDO2 hardware key enforcement for all root and admin roles.\n"
            "3. Exception Elimination: Disable legacy single-factor authentication protocols and service account interactive logins.\n"
            "4. Verification & Audit: Export IAM access logs and conduct automated verification test for compliance sign-off."
        )
        expected_outcome = "100% of privileged access requires verified MFA. Zero single-factor administrative access pathways exist."
    elif "BREACH" in cat or "DPDP-SEC-8.6" in cid or "RS.CO" in cid:
        rec_action = (
            f"Establish formal statutory personal data breach response procedures guaranteeing notification "
            f"to the regulatory board (DPB / CERT-In) and affected data principals within statutory timelines (6 to 72 hours)."
        )
        steps = (
            "1. Runbook Formulation: Create a step-by-step Data Breach Escalation Matrix with designated Incident Commanders.\n"
            "2. Forensic Tooling: Pre-configure forensic log aggregation and breach severity scoring automation.\n"
            "3. Communication Templates: Author approved notification templates for regulatory authorities and affected principals.\n"
            "4. Tabletop Simulation: Execute an annual breach response tabletop drill and document audit proof."
        )
        expected_outcome = "Formal SOP operationalized with automated notification SLA guarantees and documented drill evidence."
    elif "SUPPLY" in cat or "GV.SC" in cid:
        rec_action = (
            f"Implement a formal Third-Party Cybersecurity Risk Management (TPCRM) program requiring annual "
            f"SOC 2 Type II or ISO 27001 audit verification for all Tier-1 technology and cloud vendors."
        )
        steps = (
            "1. Vendor Inventory: Catalog all third-party software, subprocessors, and external cloud services with data access.\n"
            "2. Due Diligence Workflow: Mandate security assessments and contractual compliance clauses (DPA, SLAs, audit rights).\n"
            "3. Audit Collection: Collect and review current SOC 2 Type II reports or ISO certifications for all critical suppliers.\n"
            "4. Risk Registry: Log vendor risk ratings into centralized risk management register with annual re-audit triggers."
        )
        expected_outcome = "All critical suppliers possess verified third-party audit reports and active data processing agreements."
    elif "PRIVACY" in cat or "CONSENT" in cat or "DPDP" in cid:
        rec_action = (
            f"Deploy digital consent management infrastructure providing itemized notices in scheduled languages "
            f"and self-service digital consent withdrawal mechanisms as mandated by Section 6(4) of the DPDP Act 2023."
        )
        steps = (
            "1. Notice Formulation: Author granular, itemized notices specifying purpose and processing categories.\n"
            "2. UI/UX Implementation: Deploy self-service consent preference center accessible via user account settings.\n"
            "3. Downstream Sync: Automate consent withdrawal propagation to backend databases and subprocessors within 48 hours.\n"
            "4. DPO Audit: Verify consent logs and audit trails with designated Data Protection Officer."
        )
        expected_outcome = "Digital consent preference center live with verifiable audit logs and automated withdrawal workflows."
    else:
        rec_action = (
            f"Formulate and publish comprehensive Standard Operating Procedures (SOP) satisfying all "
            f"sub-requirements of control {cid} ({ctitle}) with mandatory periodic compliance reviews."
        )
        steps = (
            "1. Gap Analysis: Review specific unaddressed requirements with system owners.\n"
            "2. Document Drafting: Author operational policy, technical runbooks, and logging guidelines.\n"
            "3. Technical Implementation: Configure automated guardrails and logging telemetry supporting the policy.\n"
            "4. Executive Approval: Secure CISO/GRC sign-off and distribute to relevant operational teams."
        )
        expected_outcome = f"Approved and published operational procedure with automated controls satisfying {cid} requirements."

    assigned_to = derive_role_assignee(cat, cid)
    due_date = calculate_sla_due_date(priority)

    return {
        "finding_id": finding.id,
        "title": title,
        "problem_statement": problem,
        "recommended_action": rec_action,
        "implementation_steps": steps,
        "expected_outcome": expected_outcome,
        "priority": priority,
        "status": "OPEN",
        "assigned_to": assigned_to,
        "due_date": due_date,
    }


def generate_prescriptive_remediation_plan(finding: Finding) -> Dict[str, Any]:
    """
    Generates structured, context-aware remediation runbooks using the active LLM
    when configured, with safe fallback to deterministic category templates.
    """
    fallback_plan = _generate_template_remediation_plan(finding)
    if resolve_provider() == "local":
        return fallback_plan

    ctrl = finding.control
    cid = ctrl.control_id if ctrl else "CTRL"
    ctitle = ctrl.title if ctrl else finding.title
    cat = ctrl.category if ctrl else "General"
    evidence_snippets = "\n".join(
        f"- (Page {ev.page_number}, {ev.section}): {ev.snippet}"
        for ev in (finding.evidence_items or [])[:3]
    ) or "None cited."

    system_prompt = (
        "You are a Principal Security & Compliance Engineer writing an actionable remediation runbook.\n"
        "Return strictly JSON with keys: title, problem_statement, recommended_action, "
        "implementation_steps (a single string with 4 numbered steps separated by newlines), expected_outcome."
    )
    user_prompt = (
        f"Control: {cid} - {ctitle} ({cat})\n"
        f"Finding Status: {finding.status} | Severity: {finding.severity}\n"
        f"Explanation: {finding.explanation}\n"
        f"Missing Requirements: {finding.missing_requirements or 'N/A'}\n"
        f"Evidence Excerpts:\n{evidence_snippets}\n\n"
        "Generate a concise, practical, audit-ready 4-step engineering remediation runbook in JSON."
    )

    parsed, _ = generate_structured_json(system_prompt, user_prompt, temperature=0.2)
    if not parsed:
        return fallback_plan

    steps_val = parsed.get("implementation_steps")
    if isinstance(steps_val, list):
        steps_val = "\n".join(str(s) for s in steps_val)

    return {
        **fallback_plan,
        "title": str(parsed.get("title") or fallback_plan["title"])[:250],
        "problem_statement": str(parsed.get("problem_statement") or fallback_plan["problem_statement"]),
        "recommended_action": str(parsed.get("recommended_action") or fallback_plan["recommended_action"]),
        "implementation_steps": str(steps_val or fallback_plan["implementation_steps"]),
        "expected_outcome": str(parsed.get("expected_outcome") or fallback_plan["expected_outcome"]),
    }


def create_remediation_task_for_finding(
    db: Session,
    finding_id: int,
    overrides: Optional[Dict[str, Any]] = None
) -> RemediationTask:
    """Creates and persists an actionable RemediationTask for a finding."""
    finding = db.query(Finding).filter(Finding.id == finding_id).first()
    if not finding:
        raise ValueError(f"Finding with ID {finding_id} not found.")

    plan = generate_prescriptive_remediation_plan(finding)
    if overrides:
        plan.update(overrides)

    # Check if a task already exists for this finding
    task = db.query(RemediationTask).filter(RemediationTask.finding_id == finding_id).first()
    if not task:
        task = RemediationTask(
            finding_id=finding.id,
            title=plan["title"],
            problem_statement=plan["problem_statement"],
            recommended_action=plan["recommended_action"],
            implementation_steps=plan["implementation_steps"],
            expected_outcome=plan["expected_outcome"],
            priority=plan["priority"],
            status=plan.get("status", "OPEN"),
            assigned_to=plan.get("assigned_to"),
            due_date=plan.get("due_date"),
        )
        db.add(task)
    else:
        # Update existing task
        task.title = plan["title"]
        task.problem_statement = plan["problem_statement"]
        task.recommended_action = plan["recommended_action"]
        task.implementation_steps = plan["implementation_steps"]
        task.expected_outcome = plan["expected_outcome"]
        task.priority = plan["priority"]
        if "status" in overrides if overrides else False:
            task.status = overrides["status"]
        if "assigned_to" in overrides if overrides else False:
            task.assigned_to = overrides["assigned_to"]
        if "due_date" in overrides if overrides else False:
            task.due_date = overrides["due_date"]

    db.add(AuditLog(
        entity_type="REMEDIATION_TASK",
        entity_id=str(task.id or "NEW"),
        action="CREATE_OR_UPDATE",
        details=f"Remediation task '{task.title}' generated for finding #{finding.id} ({task.priority} priority, assigned to {task.assigned_to}).",
    ))
    db.commit()
    db.refresh(task)
    return task


def batch_generate_remediation_tasks(
    db: Session,
    document_id: int
) -> List[RemediationTask]:
    """Generates remediation tasks for all unresolved findings of a document."""
    findings = db.query(Finding).filter(
        Finding.document_id == document_id,
        Finding.status.in_(("FAIL", "PARTIAL", "INSUFFICIENT_EVIDENCE"))
    ).all()

    tasks = []
    for f in findings:
        task = create_remediation_task_for_finding(db, f.id)
        tasks.append(task)

    return tasks


def update_remediation_task(
    db: Session,
    task_id: int,
    status: Optional[str] = None,
    assigned_to: Optional[str] = None,
    due_date: Optional[date] = None,
    title: Optional[str] = None,
    recommended_action: Optional[str] = None,
    implementation_steps: Optional[str] = None,
) -> RemediationTask:
    """Updates a remediation task and records an audit log for lifecycle progression."""
    task = db.query(RemediationTask).filter(RemediationTask.id == task_id).first()
    if not task:
        raise ValueError(f"Remediation task with ID {task_id} not found.")

    valid_statuses = {"OPEN", "IN_PROGRESS", "COMPLETED", "VERIFIED"}
    if status:
        st = status.upper()
        if st not in valid_statuses:
            raise ValueError(f"Invalid status '{status}'. Must be one of {valid_statuses}")
        old_status = task.status
        task.status = st
        db.add(AuditLog(
            entity_type="REMEDIATION_TASK",
            entity_id=str(task.id),
            action="STATUS_CHANGE",
            details=f"Remediation task #{task.id} status transitioned from {old_status} to {task.status}.",
        ))

    if assigned_to is not None:
        task.assigned_to = assigned_to
    if due_date is not None:
        task.due_date = due_date
    if title is not None:
        task.title = title
    if recommended_action is not None:
        task.recommended_action = recommended_action
    if implementation_steps is not None:
        task.implementation_steps = implementation_steps

    db.commit()
    db.refresh(task)
    return task
