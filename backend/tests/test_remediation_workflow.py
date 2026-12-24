import os
import sys
import unittest
from datetime import date, timedelta
from fastapi.testclient import TestClient

# Ensure backend directory is in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.core.database import SessionLocal
from app.models.user import AuditLog
from app.models.document import Document
from app.models.compliance import Framework, Control, Requirement
from app.models.finding import Finding, Evidence
from app.models.workflow import RemediationTask
from app.main import app
from app.services.remediation_engine import (
    calculate_sla_due_date,
    derive_role_assignee,
    generate_prescriptive_remediation_plan,
    create_remediation_task_for_finding,
    batch_generate_remediation_tasks,
    update_remediation_task,
    SLA_DAYS_BY_PRIORITY,
)


class TestRemediationWorkflow(unittest.TestCase):
    """
    Comprehensive test suite verifying AI-generated remediation recommendations,
    SLA calculation, role assignment, lifecycle state transitions, audit logging,
    and REST endpoints.
    """

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.db = SessionLocal()

        # Create test framework
        cls.fw = cls.db.query(Framework).filter(Framework.code == "TEST-FW-REM").first()
        if not cls.fw:
            cls.fw = Framework(
                name="Remediation Test Framework",
                code="TEST-FW-REM",
                version="1.0",
                description="Test Framework for Remediation Engine",
            )
            cls.db.add(cls.fw)
            cls.db.commit()
            cls.db.refresh(cls.fw)

        # Create test controls
        cls.ctrl_access = cls.db.query(Control).filter(Control.control_id == "REM.AA-01").first()
        if not cls.ctrl_access:
            cls.ctrl_access = Control(
                framework_id=cls.fw.id,
                control_id="REM.AA-01",
                title="Privileged Identity & Access Management",
                category="PROTECT / ACCESS",
                description="All privileged access must enforce phishing-resistant MFA.",
            )
            cls.db.add(cls.ctrl_access)

        cls.ctrl_breach = cls.db.query(Control).filter(Control.control_id == "REM.RS-02").first()
        if not cls.ctrl_breach:
            cls.ctrl_breach = Control(
                framework_id=cls.fw.id,
                control_id="REM.RS-02",
                title="Statutory Incident Response Escalation",
                category="RESPOND / BREACH",
                description="Breaches must be reported within statutory 6-hour windows.",
            )
            cls.db.add(cls.ctrl_breach)

        cls.ctrl_privacy = cls.db.query(Control).filter(Control.control_id == "REM.DPDP-06").first()
        if not cls.ctrl_privacy:
            cls.ctrl_privacy = Control(
                framework_id=cls.fw.id,
                control_id="REM.DPDP-06",
                title="Digital Consent Preference & Withdrawal",
                category="PRIVACY / CONSENT",
                description="Itemized notice and withdrawal mechanism.",
            )
            cls.db.add(cls.ctrl_privacy)

        cls.db.commit()

        # Create test document
        cls.doc = cls.db.query(Document).filter(Document.filename == "remediation_test_policy.pdf").first()
        if not cls.doc:
            cls.doc = Document(
                filename="remediation_test_policy.pdf",
                file_path="/storage/remediation_test.pdf",
                file_type="pdf",
                file_size=10240,
                sha256_hash="rem_hash_999",
                status="PROCESSED",
                page_count=3,
            )
            cls.db.add(cls.doc)
            cls.db.commit()
            cls.db.refresh(cls.doc)

        # Create test findings
        cls.f_fail = Finding(
            document_id=cls.doc.id,
            control_id=cls.ctrl_access.id,
            title="Single-Factor Admin Passwords Permitted",
            status="FAIL",
            severity="CRITICAL",
            risk_score=88,
            confidence=0.96,
            explanation="Section 2.1 explicitly permits local passwords without MFA for root access.",
            missing_requirements="Enforcement of phishing-resistant MFA.",
            recommendation="Enforce phishing-resistant MFA across all administrative accounts.",
        )
        cls.f_partial = Finding(
            document_id=cls.doc.id,
            control_id=cls.ctrl_breach.id,
            title="Breach Escalation Lacks Statutory 6-Hour SLA",
            status="PARTIAL",
            severity="HIGH",
            risk_score=72,
            confidence=0.88,
            explanation="Breach reporting SOP lacks specific 6-hour CERT-In reporting timeline.",
            missing_requirements="CERT-In 6-hour reporting requirement.",
            recommendation="Update incident response plan to require notification within 6 hours.",
        )
        cls.f_insufficient = Finding(
            document_id=cls.doc.id,
            control_id=cls.ctrl_privacy.id,
            title="No Digital Consent Withdrawal Procedure Found",
            status="INSUFFICIENT_EVIDENCE",
            severity="MEDIUM",
            risk_score=52,
            confidence=0.75,
            explanation="Document contains zero documentation regarding consent withdrawal mechanisms.",
            missing_requirements="Self-service consent revocation portal.",
            recommendation="Implement digital consent revocation workflow per DPDP Section 6.",
        )
        cls.f_pass = Finding(
            document_id=cls.doc.id,
            control_id=cls.ctrl_access.id,
            title="Compliant Password Complexity",
            status="PASS",
            severity="LOW",
            risk_score=15,
            confidence=0.92,
            explanation="Password complexity rules meet standard.",
            recommendation="Maintain current password length and complexity controls.",
        )
        cls.db.add_all([cls.f_fail, cls.f_partial, cls.f_insufficient, cls.f_pass])
        cls.db.commit()
        cls.db.refresh(cls.f_fail)
        cls.db.refresh(cls.f_partial)
        cls.db.refresh(cls.f_insufficient)
        cls.db.refresh(cls.f_pass)

        # Add evidence to f_fail
        cls.ev = Evidence(
            finding_id=cls.f_fail.id,
            document_id=cls.doc.id,
            snippet="Administrators may log into cloud infrastructure with master username and password.",
            page_number=1,
            section="1. Admin Credentials",
            confidence=0.95,
        )
        cls.db.add(cls.ev)
        cls.db.commit()

    @classmethod
    def tearDownClass(cls):
        # Clean up test remediation tasks
        tasks = cls.db.query(RemediationTask).filter(
            RemediationTask.finding_id.in_([cls.f_fail.id, cls.f_partial.id, cls.f_insufficient.id, cls.f_pass.id])
        ).all()
        for t in tasks:
            cls.db.delete(t)

        # Clean up evidence
        evs = cls.db.query(Evidence).filter(Evidence.finding_id.in_([cls.f_fail.id, cls.f_partial.id, cls.f_insufficient.id, cls.f_pass.id])).all()
        for ev in evs:
            cls.db.delete(ev)

        # Clean up findings
        cls.db.delete(cls.f_fail)
        cls.db.delete(cls.f_partial)
        cls.db.delete(cls.f_insufficient)
        cls.db.delete(cls.f_pass)

        # Clean up doc
        cls.db.delete(cls.doc)

        # Clean up controls & framework
        cls.db.delete(cls.ctrl_access)
        cls.db.delete(cls.ctrl_breach)
        cls.db.delete(cls.ctrl_privacy)
        cls.db.delete(cls.fw)

        cls.db.commit()
        cls.db.close()

    def test_01_sla_due_date_calculation(self):
        """Verify SLA offsets: CRITICAL: 7d, HIGH: 14d, MEDIUM: 30d, LOW: 60d."""
        today = date.today()
        self.assertEqual(calculate_sla_due_date("CRITICAL"), today + timedelta(days=7))
        self.assertEqual(calculate_sla_due_date("HIGH"), today + timedelta(days=14))
        self.assertEqual(calculate_sla_due_date("MEDIUM"), today + timedelta(days=30))
        self.assertEqual(calculate_sla_due_date("LOW"), today + timedelta(days=60))
        self.assertEqual(calculate_sla_due_date("unknown"), today + timedelta(days=30))

    def test_02_derive_role_assignee(self):
        """Verify intelligent role assignment by domain."""
        self.assertIn("IAM", derive_role_assignee("ACCESS", "REM.AA-01"))
        self.assertIn("Incident", derive_role_assignee("BREACH", "REM.RS-02"))
        self.assertIn("Protection Officer", derive_role_assignee("PRIVACY", "REM.DPDP-06"))
        self.assertIn("Third-Party", derive_role_assignee("SUPPLY", "GV.SC-01"))
        self.assertEqual(derive_role_assignee("OTHER", "OTHER-01"), "Compliance Operations Team")

    def test_03_generate_prescriptive_remediation_plan(self):
        """Verify prescriptive 4-step engineering runbooks and metadata."""
        plan = generate_prescriptive_remediation_plan(self.f_fail)
        self.assertEqual(plan["finding_id"], self.f_fail.id)
        self.assertIn("REM.AA-01", plan["title"])
        self.assertIn("prohibited non-compliant practices", plan["problem_statement"])
        self.assertIn("Multi-Factor Authentication", plan["recommended_action"])
        self.assertIn("1. Architecture Review:", plan["implementation_steps"])
        self.assertIn("2. Policy Enforcement:", plan["implementation_steps"])
        self.assertIn("3. Exception Elimination:", plan["implementation_steps"])
        self.assertIn("4. Verification & Audit:", plan["implementation_steps"])
        self.assertEqual(plan["priority"], "CRITICAL")
        self.assertEqual(plan["status"], "OPEN")
        self.assertIn("IAM", plan["assigned_to"])
        self.assertEqual(plan["due_date"], date.today() + timedelta(days=7))

    def test_04_create_and_persist_remediation_task(self):
        """Verify DB persistence of RemediationTask and AuditLog creation."""
        task = create_remediation_task_for_finding(self.db, self.f_fail.id)
        self.assertIsNotNone(task.id)
        self.assertEqual(task.finding_id, self.f_fail.id)
        self.assertEqual(task.status, "OPEN")
        self.assertEqual(task.priority, "CRITICAL")

        # Verify audit log was recorded
        audit = self.db.query(AuditLog).filter(
            AuditLog.entity_type == "REMEDIATION_TASK",
            AuditLog.action == "CREATE_OR_UPDATE"
        ).first()
        self.assertIsNotNone(audit)

    def test_05_remediation_lifecycle_state_machine(self):
        """Verify strict OPEN -> IN_PROGRESS -> COMPLETED -> VERIFIED transitions."""
        task = create_remediation_task_for_finding(self.db, self.f_fail.id)

        # OPEN -> IN_PROGRESS
        t1 = update_remediation_task(self.db, task.id, status="IN_PROGRESS")
        self.assertEqual(t1.status, "IN_PROGRESS")

        # IN_PROGRESS -> COMPLETED
        t2 = update_remediation_task(self.db, task.id, status="COMPLETED")
        self.assertEqual(t2.status, "COMPLETED")

        # COMPLETED -> VERIFIED
        t3 = update_remediation_task(self.db, task.id, status="VERIFIED")
        self.assertEqual(t3.status, "VERIFIED")

        # Invalid status must raise ValueError
        with self.assertRaises(ValueError):
            update_remediation_task(self.db, task.id, status="INVALID_STATUS")

    def test_06_batch_generate_remediation_tasks(self):
        """Verify batch generation creates tasks for FAIL, PARTIAL, INSUFFICIENT_EVIDENCE only."""
        tasks = batch_generate_remediation_tasks(self.db, self.doc.id)
        # Should generate tasks for f_fail, f_partial, f_insufficient (not f_pass)
        self.assertEqual(len(tasks), 3)
        finding_ids = {t.finding_id for t in tasks}
        self.assertIn(self.f_fail.id, finding_ids)
        self.assertIn(self.f_partial.id, finding_ids)
        self.assertIn(self.f_insufficient.id, finding_ids)
        self.assertNotIn(self.f_pass.id, finding_ids)

    def test_07_api_generate_and_list_remediation(self):
        """Test API endpoints: POST /api/remediation/generate/{finding_id} and GET /api/remediation."""
        res = self.client.post(f"/api/remediation/generate/{self.f_partial.id}")
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["finding_id"], self.f_partial.id)
        task_id = data["task_id"]

        # List remediation tasks
        list_res = self.client.get("/api/remediation")
        self.assertEqual(list_res.status_code, 200)
        items = list_res.json()
        self.assertTrue(any(item["id"] == task_id for item in items))

        # Filter by priority
        filter_res = self.client.get("/api/remediation?priority=HIGH")
        self.assertEqual(filter_res.status_code, 200)
        high_items = filter_res.json()
        self.assertTrue(all(item["priority"] == "HIGH" for item in high_items))

    def test_08_api_get_remediation_detail(self):
        """Test GET /api/remediation/{task_id} returns linked finding and evidence."""
        gen_res = self.client.post(f"/api/remediation/generate/{self.f_fail.id}")
        task_id = gen_res.json()["task_id"]

        res = self.client.get(f"/api/remediation/{task_id}")
        self.assertEqual(res.status_code, 200)
        detail = res.json()
        self.assertEqual(detail["id"], task_id)
        self.assertEqual(detail["finding"]["control_id"], "REM.AA-01")
        self.assertTrue(len(detail["finding"]["evidence"]) >= 1)
        self.assertIn("Administrators may log into cloud infrastructure", detail["finding"]["evidence"][0]["snippet"])

    def test_09_api_batch_generate_document_remediations(self):
        """Test POST /api/remediation/generate-all/{document_id}."""
        res = self.client.post(f"/api/remediation/generate-all/{self.doc.id}")
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["document_id"], self.doc.id)
        self.assertEqual(data["total_generated"], 3)

    def test_10_api_update_remediation_lifecycle(self):
        """Test PUT /api/remediation/{task_id} updating status, assignee, and due date."""
        gen_res = self.client.post(f"/api/remediation/generate/{self.f_fail.id}")
        task_id = gen_res.json()["task_id"]

        update_payload = {
            "status": "IN_PROGRESS",
            "assigned_to": "Staff Security Architect",
            "due_date": "2026-10-01",
        }
        res = self.client.put(f"/api/remediation/{task_id}", json=update_payload)
        self.assertEqual(res.status_code, 200)
        res_data = res.json()
        self.assertEqual(res_data["status"], "IN_PROGRESS")
        self.assertEqual(res_data["assigned_to"], "Staff Security Architect")
        self.assertEqual(res_data["due_date"], "2026-10-01")

        # Invalid status returns 400
        bad_res = self.client.put(f"/api/remediation/{task_id}", json={"status": "INVALID_STATE"})
        self.assertEqual(bad_res.status_code, 400)

    def test_11_api_create_custom_remediation_task(self):
        """Test POST /api/remediation for manual task creation."""
        payload = {
            "finding_id": self.f_insufficient.id,
            "title": "Custom: Deploy Consent Revocation Portal",
            "problem_statement": "Manual custom requirement for consent withdrawal.",
            "recommended_action": "Build front-end widget in user profile settings.",
            "implementation_steps": "1. Build widget.\n2. Wire to backend consent microservice.",
            "expected_outcome": "Users can revoke marketing consent in 1 click.",
            "priority": "MEDIUM",
            "status": "OPEN",
            "assigned_to": "Full-Stack Web Team",
            "due_date": "2026-10-15",
        }
        res = self.client.post("/api/remediation", json=payload)
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["title"], payload["title"])
        self.assertEqual(data["priority"], "MEDIUM")
        self.assertEqual(data["assigned_to"], "Full-Stack Web Team")

    def test_12_api_delete_remediation_task(self):
        """Test DELETE /api/remediation/{task_id}."""
        gen_res = self.client.post(f"/api/remediation/generate/{self.f_insufficient.id}")
        task_id = gen_res.json()["task_id"]

        del_res = self.client.delete(f"/api/remediation/{task_id}")
        self.assertEqual(del_res.status_code, 200)

        # Verify 404 on get
        get_res = self.client.get(f"/api/remediation/{task_id}")
        self.assertEqual(get_res.status_code, 404)


if __name__ == "__main__":
    unittest.main()
