import os
import sys
import unittest
from fastapi.testclient import TestClient

# Ensure backend directory is in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.core.database import SessionLocal
from app.models.document import Document, DocumentChunk
from app.models.compliance import Framework, Control, Requirement
from app.models.finding import Finding, Evidence
from app.models.workflow import RemediationTask
from app.main import app


class TestDashboardAnalytics(unittest.TestCase):
    """
    Unit and integration test suite verifying dynamic compliance scoring, framework scores,
    risk quartile distribution, human attestation breakdown, domain categories, corpus stats,
    and multi-criteria filtering on the executive dashboard.
    """

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.db = SessionLocal()

        # 1. Create Test Frameworks
        cls.fw1 = cls.db.query(Framework).filter(Framework.code == "DASH-FW-NIST").first()
        if not cls.fw1:
            cls.fw1 = Framework(
                name="Dashboard NIST CSF",
                code="DASH-FW-NIST",
                version="2.0",
                description="Framework 1 for Dashboard Analytics",
            )
            cls.db.add(cls.fw1)

        cls.fw2 = cls.db.query(Framework).filter(Framework.code == "DASH-FW-DPDP").first()
        if not cls.fw2:
            cls.fw2 = Framework(
                name="Dashboard DPDP Act",
                code="DASH-FW-DPDP",
                version="2023",
                description="Framework 2 for Dashboard Analytics",
            )
            cls.db.add(cls.fw2)

        cls.db.commit()
        cls.db.refresh(cls.fw1)
        cls.db.refresh(cls.fw2)

        # 2. Create Controls
        cls.c1 = Control(
            framework_id=cls.fw1.id,
            control_id="DASH.PR-01",
            title="MFA for Admins",
            category="PROTECT / ACCESS",
            description="MFA control",
        )
        cls.c2 = Control(
            framework_id=cls.fw1.id,
            control_id="DASH.RS-01",
            title="Incident Escalation",
            category="RESPOND / BREACH",
            description="Incident control",
        )
        cls.c3 = Control(
            framework_id=cls.fw2.id,
            control_id="DASH.DPDP-01",
            title="Consent Mechanism",
            category="PRIVACY / CONSENT",
            description="DPDP consent",
        )
        cls.db.add_all([cls.c1, cls.c2, cls.c3])
        cls.db.commit()
        cls.db.refresh(cls.c1)
        cls.db.refresh(cls.c2)
        cls.db.refresh(cls.c3)

        # 3. Create Documents
        cls.doc1 = Document(
            filename="dashboard_policy_alpha.pdf",
            file_path="/storage/dash_alpha.pdf",
            file_type="pdf",
            file_size=10240,
            sha256_hash="dash_hash_a1",
            status="PROCESSED",
            page_count=3,
        )
        cls.doc2 = Document(
            filename="dashboard_policy_beta.docx",
            file_path="/storage/dash_beta.docx",
            file_type="docx",
            file_size=5120,
            sha256_hash="dash_hash_b2",
            status="PROCESSED",
            page_count=2,
        )
        cls.db.add_all([cls.doc1, cls.doc2])
        cls.db.commit()
        cls.db.refresh(cls.doc1)
        cls.db.refresh(cls.doc2)

        # 4. Create Document Chunks
        cls.chunk1 = DocumentChunk(document_id=cls.doc1.id, chunk_index=0, page_number=1, content="Chunk Alpha 1")
        cls.chunk2 = DocumentChunk(document_id=cls.doc1.id, chunk_index=1, page_number=2, content="Chunk Alpha 2")
        cls.chunk3 = DocumentChunk(document_id=cls.doc2.id, chunk_index=0, page_number=1, content="Chunk Beta 1")
        cls.db.add_all([cls.chunk1, cls.chunk2, cls.chunk3])
        cls.db.commit()

        # 5. Create Findings with controlled statuses, severities, and risk scores
        # doc1 findings
        cls.f1 = Finding(
            document_id=cls.doc1.id,
            control_id=cls.c1.id,
            title="Compliant MFA Implementation",
            status="PASS",
            severity="LOW",
            risk_score=10,
            confidence=0.98,
            explanation="MFA enforced.",
            recommendation="Maintain policy.",
            reviewer_decision="APPROVED",
        )
        cls.f2 = Finding(
            document_id=cls.doc1.id,
            control_id=cls.c2.id,
            title="Partial Incident SOP",
            status="PARTIAL",
            severity="MEDIUM",
            risk_score=35,
            confidence=0.85,
            explanation="Partial breach SOP.",
            recommendation="Add 6hr SLA.",
            reviewer_decision="PENDING",
        )
        # doc2 findings
        cls.f3 = Finding(
            document_id=cls.doc2.id,
            control_id=cls.c3.id,
            title="Unimplemented Consent Revocation",
            status="FAIL",
            severity="CRITICAL",
            risk_score=85,
            confidence=0.90,
            explanation="No revocation found.",
            recommendation="Build digital portal.",
            reviewer_decision="REJECTED",
        )
        cls.f4 = Finding(
            document_id=cls.doc2.id,
            control_id=cls.c1.id,
            title="Secondary Audit Review",
            status="PARTIAL",
            severity="HIGH",
            risk_score=60,
            confidence=0.80,
            explanation="Secondary audit finding.",
            recommendation="Resolve gaps.",
            reviewer_decision="MODIFIED",
        )
        cls.db.add_all([cls.f1, cls.f2, cls.f3, cls.f4])
        cls.db.commit()
        cls.db.refresh(cls.f1)
        cls.db.refresh(cls.f2)
        cls.db.refresh(cls.f3)
        cls.db.refresh(cls.f4)

        # 6. Add Evidence to f1
        cls.ev1 = Evidence(
            finding_id=cls.f1.id,
            document_id=cls.doc1.id,
            snippet="All administrators must use hardware tokens.",
            page_number=1,
            section="Section 1. Access",
            confidence=0.95,
        )
        cls.db.add(cls.ev1)
        cls.db.commit()

        # 7. Add Remediation Task for f3
        cls.task1 = RemediationTask(
            finding_id=cls.f3.id,
            title="Deploy Digital Consent Portal",
            problem_statement="Consent revocation missing.",
            recommended_action="Implement DPDP portal.",
            implementation_steps="1. Plan. 2. Build.",
            expected_outcome="Compliant portal.",
            priority="CRITICAL",
            status="OPEN",
            assigned_to="Privacy Lead",
        )
        cls.db.add(cls.task1)
        cls.db.commit()

    @classmethod
    def tearDownClass(cls):
        # Cleanup
        cls.db.delete(cls.task1)
        cls.db.delete(cls.ev1)
        cls.db.delete(cls.f1)
        cls.db.delete(cls.f2)
        cls.db.delete(cls.f3)
        cls.db.delete(cls.f4)
        cls.db.delete(cls.chunk1)
        cls.db.delete(cls.chunk2)
        cls.db.delete(cls.chunk3)
        cls.db.delete(cls.doc1)
        cls.db.delete(cls.doc2)
        cls.db.delete(cls.c1)
        cls.db.delete(cls.c2)
        cls.db.delete(cls.c3)
        cls.db.delete(cls.fw1)
        cls.db.delete(cls.fw2)
        cls.db.commit()
        cls.db.close()

    def test_01_overall_compliance_score(self):
        """Verify dynamic overall compliance score formula."""
        res = self.client.get("/api/dashboard/overview")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        # Score is calculated dynamically across all findings:
        # 0 <= score <= 100
        self.assertIsInstance(data["overall_compliance_score"], int)
        self.assertGreaterEqual(data["overall_compliance_score"], 0)
        self.assertLessEqual(data["overall_compliance_score"], 100)

    def test_02_severity_breakdown(self):
        """Verify dynamic findings severity breakdown counts."""
        res = self.client.get("/api/dashboard/overview")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        sev = data["severity_breakdown"]
        self.assertGreaterEqual(sev["critical"], 1)
        self.assertGreaterEqual(sev["high"], 1)
        self.assertGreaterEqual(sev["medium"], 1)
        self.assertGreaterEqual(sev["low"], 1)

    def test_03_risk_distribution_quartiles(self):
        """Verify risk score distribution across 4 quartiles and average/max scores."""
        res = self.client.get("/api/dashboard/overview")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        risk = data.get("risk_distribution")
        self.assertIsNotNone(risk)
        self.assertGreaterEqual(risk["low_count"], 1)       # f1 has score 10
        self.assertGreaterEqual(risk["medium_count"], 1)    # f2 has score 35
        self.assertGreaterEqual(risk["high_count"], 1)      # f4 has score 60
        self.assertGreaterEqual(risk["critical_count"], 1)  # f3 has score 85
        self.assertGreaterEqual(risk["average_score"], 10.0)
        self.assertGreaterEqual(risk["max_score"], 85)

    def test_04_attestation_breakdown(self):
        """Verify human attestation breakdown counts."""
        res = self.client.get("/api/dashboard/overview")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        att = data.get("attestation_breakdown")
        self.assertIsNotNone(att)
        self.assertGreaterEqual(att["pending"], 1)   # f2
        self.assertGreaterEqual(att["approved"], 1)  # f1
        self.assertGreaterEqual(att["rejected"], 1)  # f3
        self.assertGreaterEqual(att["modified"], 1)  # f4

    def test_05_evidence_corpus_stats(self):
        """Verify evidence corpus stats accurately counts documents, chunks, and findings."""
        res = self.client.get("/api/dashboard/overview")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        corpus = data.get("corpus_stats")
        self.assertIsNotNone(corpus)
        self.assertGreaterEqual(corpus["total_documents"], 2)
        self.assertGreaterEqual(corpus["total_chunks"], 3)
        self.assertGreaterEqual(corpus["total_findings"], 4)
        self.assertGreaterEqual(corpus["total_evidence_items"], 1)
        self.assertIn("dashboard_policy", corpus["latest_document_name"])

    def test_06_filter_dashboard_by_document(self):
        """Verify filtering dashboard overview by document_id calculates scoped metrics."""
        res_doc1 = self.client.get(f"/api/dashboard/overview?document_id={self.doc1.id}")
        self.assertEqual(res_doc1.status_code, 200)
        data1 = res_doc1.json()

        # doc1 only has f1 (PASS, 10, LOW) and f2 (PARTIAL, 35, MEDIUM)
        # Pass = 1.0, Partial = 0.5 -> (1.0 + 0.5) / 2 = 75%
        self.assertEqual(data1["overall_compliance_score"], 75)
        self.assertEqual(data1["severity_breakdown"]["critical"], 0)
        self.assertEqual(data1["severity_breakdown"]["high"], 0)
        self.assertEqual(data1["severity_breakdown"]["medium"], 1)
        self.assertEqual(data1["severity_breakdown"]["low"], 1)
        self.assertEqual(data1["active_filters"]["document_id"], self.doc1.id)

    def test_07_filter_dashboard_by_framework(self):
        """Verify filtering dashboard overview by framework_code."""
        res_fw = self.client.get("/api/dashboard/overview?framework_code=DASH-FW-NIST")
        self.assertEqual(res_fw.status_code, 200)
        data_fw = res_fw.json()

        # Only DASH-FW-NIST controls should be in framework_scores
        fw_codes = [f["code"] for f in data_fw["framework_scores"]]
        self.assertEqual(fw_codes, ["DASH-FW-NIST"])
        self.assertEqual(data_fw["active_filters"]["framework_code"], "DASH-FW-NIST")

    def test_08_compliance_trend_chronology(self):
        """Verify compliance trend returns points reflecting progressive trajectory."""
        res = self.client.get("/api/dashboard/overview")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        trend = data["compliance_trend"]
        self.assertGreaterEqual(len(trend), 3)
        self.assertEqual(trend[-1]["date"], "Current Posture")
        self.assertEqual(trend[-1]["score"], max(5, data["overall_compliance_score"]))


if __name__ == "__main__":
    unittest.main()
