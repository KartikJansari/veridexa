import os
import sys
import unittest
from fastapi.testclient import TestClient

# Ensure backend directory is in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.core.database import SessionLocal
from app.models.user import AuditLog
from app.models.document import Document
from app.models.compliance import Framework, Control, Requirement
from app.models.finding import Finding, Evidence
from app.models.workflow import Review
from app.main import app
from app.services.review_engine import (
    validate_reviewer_action,
    process_finding_review,
    get_finding_review_history,
    get_review_queue_findings,
    VALID_REVIEW_ACTIONS,
)


class TestHumanReviewWorkflow(unittest.TestCase):
    """
    Comprehensive test suite verifying human review actions (APPROVE, REJECT, MODIFY, MARK_REVIEWED),
    mandatory reviewer justifications, compliance status overrides, immutable review history,
    audit trail logging, and review REST endpoints.
    """

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.db = SessionLocal()

        # 1. Create Test Framework & Control
        cls.fw = cls.db.query(Framework).filter(Framework.code == "TEST-FW-REV").first()
        if not cls.fw:
            cls.fw = Framework(
                name="Review Test Framework",
                code="TEST-FW-REV",
                version="1.0",
                description="Test Framework for Human Review Workflow",
            )
            cls.db.add(cls.fw)
            cls.db.commit()
            cls.db.refresh(cls.fw)

        cls.ctrl = cls.db.query(Control).filter(Control.control_id == "REV.PR-01").first()
        if not cls.ctrl:
            cls.ctrl = Control(
                framework_id=cls.fw.id,
                control_id="REV.PR-01",
                title="Cryptographic Key Storage & Safeguards",
                category="PROTECT / CRYPTO",
                description="KMS keys must be rotated at least annually with access restricted.",
            )
            cls.db.add(cls.ctrl)
            cls.db.commit()
            cls.db.refresh(cls.ctrl)

        # 3. Create Test Document
        cls.doc = cls.db.query(Document).filter(Document.filename == "review_test_policy.docx").first()
        if not cls.doc:
            cls.doc = Document(
                filename="review_test_policy.docx",
                file_path="/storage/review_test.docx",
                file_type="docx",
                file_size=8192,
                sha256_hash="rev_hash_111",
                status="PROCESSED",
                page_count=2,
            )
            cls.db.add(cls.doc)
            cls.db.commit()
            cls.db.refresh(cls.doc)

        # 4. Create Test Findings
        cls.f_pending = Finding(
            document_id=cls.doc.id,
            control_id=cls.ctrl.id,
            title="KMS Key Rotation Not Documented",
            status="FAIL",
            severity="HIGH",
            risk_score=75,
            confidence=0.92,
            explanation="Policy does not mention annual key rotation cadence.",
            missing_requirements="Mandatory annual key rotation SOP.",
            recommendation="Update KMS operational policy to mandate 365-day automated rotation.",
            reviewer_decision="PENDING",
        )
        cls.f_modify = Finding(
            document_id=cls.doc.id,
            control_id=cls.ctrl.id,
            title="Weak Key Custody Protocol",
            status="FAIL",
            severity="CRITICAL",
            risk_score=90,
            confidence=0.88,
            explanation="Section 3 lacks multi-party dual-control custody for master keys.",
            missing_requirements="Dual-control split knowledge custody.",
            recommendation="Implement HSM multi-party authorization.",
            reviewer_decision="PENDING",
        )
        cls.db.add_all([cls.f_pending, cls.f_modify])
        cls.db.commit()
        cls.db.refresh(cls.f_pending)
        cls.db.refresh(cls.f_modify)

    @classmethod
    def tearDownClass(cls):
        # Clean reviews
        cls.db.query(Review).filter(Review.finding_id.in_([cls.f_pending.id, cls.f_modify.id])).delete(synchronize_session=False)
        # Clean audit logs for these findings
        cls.db.query(AuditLog).filter(
            AuditLog.entity_type == "FINDING",
            AuditLog.entity_id.in_([str(cls.f_pending.id), str(cls.f_modify.id)])
        ).delete(synchronize_session=False)

        cls.db.delete(cls.f_pending)
        cls.db.delete(cls.f_modify)
        cls.db.delete(cls.doc)
        cls.db.delete(cls.ctrl)
        cls.db.delete(cls.fw)
        cls.db.commit()
        cls.db.close()

    def test_01_validate_reviewer_actions(self):
        """Verify action validation enforces strict set of 4 attestation states."""
        for act in ("APPROVE", "REJECT", "MODIFY", "MARK_REVIEWED"):
            self.assertEqual(validate_reviewer_action(act), act)
            self.assertEqual(validate_reviewer_action(act.lower()), act)

        with self.assertRaises(ValueError):
            validate_reviewer_action("INVALID_ACTION")
        with self.assertRaises(ValueError):
            validate_reviewer_action("")

    def test_02_approve_action_and_audit_log(self):
        """Verify APPROVE action sets reviewer_decision to APPROVED and logs immutable audit trail."""
        finding, review, audit = process_finding_review(
            db=self.db,
            finding_id=self.f_pending.id,
            action="APPROVE",
            comments="Verified against supplementary AWS CloudHSM audit report. Evidence confirmed.",
        )

        self.assertEqual(finding.reviewer_decision, "APPROVED")
        self.assertEqual(finding.reviewer_comments, "Verified against supplementary AWS CloudHSM audit report. Evidence confirmed.")
        self.assertEqual(review.action, "APPROVE")
        self.assertEqual(audit.action, "REVIEW_APPROVE")
        self.assertEqual(audit.entity_type, "FINDING")
        self.assertEqual(audit.entity_id, str(self.f_pending.id))
        self.assertIn("attested as APPROVED by Compliance Reviewer", audit.details)

    def test_03_reject_action_requires_comments(self):
        """Verify REJECT action mandates a detailed justification comment (>= 5 chars)."""
        # Empty comment must fail
        with self.assertRaises(ValueError) as ctx:
            process_finding_review(
                db=self.db,
                finding_id=self.f_pending.id,
                action="REJECT",
                comments="",
            )
        self.assertIn("requires a detailed justification comment", str(ctx.exception))

        # Too short comment must fail
        with self.assertRaises(ValueError):
            process_finding_review(
                db=self.db,
                finding_id=self.f_pending.id,
                action="REJECT",
                comments="Bad",
            )

        # Valid comment succeeds
        finding, review, audit = process_finding_review(
            db=self.db,
            finding_id=self.f_pending.id,
            action="REJECT",
            comments="AI hallucinated lack of rotation; Section 4.2 explicitly mandates 90-day automated key cycling.",
        )
        self.assertEqual(finding.reviewer_decision, "REJECTED")
        self.assertEqual(review.action, "REJECT")
        self.assertEqual(audit.action, "REVIEW_REJECT")

    def test_04_modify_action_with_auditor_overrides(self):
        """Verify MODIFY action allows overriding compliance status, severity, and risk score."""
        self.assertEqual(self.f_modify.status, "FAIL")
        self.assertEqual(self.f_modify.severity, "CRITICAL")
        self.assertEqual(self.f_modify.risk_score, 90)

        finding, review, audit = process_finding_review(
            db=self.db,
            finding_id=self.f_modify.id,
            action="MODIFY",
            comments="Compensating control identified: AWS KMS split quorum enforces dual-custody at cloud level. Downgrading to PARTIAL.",
            status_override="PARTIAL",
            severity_override="MEDIUM",
            risk_score_override=40,
        )

        self.assertEqual(finding.reviewer_decision, "MODIFIED")
        self.assertEqual(finding.status, "PARTIAL")
        self.assertEqual(finding.severity, "MEDIUM")
        self.assertEqual(finding.risk_score, 40)
        self.assertIn("Overrides:", audit.details)
        self.assertIn("Status changed from FAIL to PARTIAL", audit.details)
        self.assertIn("Severity changed from CRITICAL to MEDIUM", audit.details)
        self.assertIn("Risk score changed from 90 to 40", audit.details)

    def test_05_mark_reviewed_action(self):
        """Verify MARK_REVIEWED records attestation without changing severity or status."""
        finding, review, audit = process_finding_review(
            db=self.db,
            finding_id=self.f_modify.id,
            action="MARK_REVIEWED",
            comments="Attested for annual internal compliance filing.",
        )
        self.assertEqual(finding.reviewer_decision, "REVIEWED")
        self.assertEqual(review.action, "MARK_REVIEWED")
        self.assertEqual(audit.action, "REVIEW_MARK_REVIEWED")

    def test_06_review_history_tracking(self):
        """Verify chronological review history logs multiple sequential human reviews."""
        history = get_finding_review_history(self.db, self.f_pending.id)
        # Should have at least 2 reviews from tests 02 and 03
        self.assertGreaterEqual(len(history), 2)
        actions = [h["action"] for h in history]
        self.assertIn("APPROVE", actions)
        self.assertIn("REJECT", actions)
        self.assertEqual(history[0]["reviewer_name"], "Compliance Reviewer")

    def test_08_api_review_queue_filtering(self):
        """Test GET /api/review-queue filtering by decision status."""
        # 1. Default (PENDING)
        res_pending = self.client.get("/api/review-queue")
        self.assertEqual(res_pending.status_code, 200)

        # 2. Filter decision=REJECTED (should contain f_pending from test_03)
        res_rejected = self.client.get("/api/review-queue?decision=REJECTED")
        self.assertEqual(res_rejected.status_code, 200)
        items = res_rejected.json()
        self.assertTrue(any(item["id"] == self.f_pending.id for item in items))

        # 3. Filter decision=ALL
        res_all = self.client.get("/api/review-queue?decision=ALL")
        self.assertEqual(res_all.status_code, 200)
        all_ids = [item["id"] for item in res_all.json()]
        self.assertIn(self.f_pending.id, all_ids)
        self.assertIn(self.f_modify.id, all_ids)

    def test_09_api_submit_review_endpoint_open_workspace(self):
        """Test POST /api/review-queue/{finding_id} works cleanly without login credentials."""
        payload = {
            "action": "APPROVE",
            "comments": "Final regulatory sign-off completed via API endpoint.",
        }
        res = self.client.post(
            f"/api/review-queue/{self.f_pending.id}",
            json=payload,
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["decision"], "APPROVED")
        self.assertEqual(data["action"], "APPROVE")

    def test_11_api_get_finding_review_history(self):
        """Test GET /api/findings/{finding_id}/reviews returns chronological history."""
        res = self.client.get(f"/api/findings/{self.f_pending.id}/reviews")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["finding_id"], self.f_pending.id)
        self.assertGreaterEqual(data["reviews_count"], 2)
        self.assertEqual(data["current_decision"], "APPROVED")
        self.assertTrue(len(data["history"]) >= 2)

    def test_12_api_audit_trail_filters(self):
        """Test GET /api/audit-trail displays review actions with details."""
        res = self.client.get("/api/audit-trail?entity_type=FINDING&action=REVIEW_")
        self.assertEqual(res.status_code, 200)
        logs = res.json()
        self.assertTrue(len(logs) >= 1)
        self.assertTrue(all("REVIEW_" in l["action"] for l in logs))
        self.assertTrue(any(str(self.f_pending.id) in l["details"] for l in logs))


if __name__ == "__main__":
    unittest.main()
