import os
import sys
import unittest
from fastapi.testclient import TestClient

# Ensure backend directory is in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.core.database import SessionLocal
from app.models.document import Document, DocumentChunk
from app.models.compliance import Framework, Control
from app.models.finding import Finding, Evidence
from app.main import app
from app.services.compliance_analyzer import (
    analyze_document_compliance,
    ComplianceValidator,
    FindingSchema,
    AnalysisRunReport,
)


class TestComplianceAnalyzer(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.db = SessionLocal()

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_01_structured_json_schema_validation(self):
        """Verify analysis output conforms to structured JSON Pydantic contracts."""
        doc = self.db.query(Document).filter(Document.filename.like('%.pdf')).first()
        self.assertIsNotNone(doc, 'Should have at least one test document')

        report_dict = analyze_document_compliance(
            db=self.db,
            document_id=doc.id,
            framework_code='NIST_CSF_2_0'
        )

        # Validate through Pydantic model
        report = AnalysisRunReport(**report_dict)
        self.assertEqual(report.document_id, doc.id)
        self.assertGreater(report.total_controls, 0)
        self.assertIn('summary_counts', report_dict)

        allowed_statuses = {'PASS', 'PARTIAL', 'FAIL', 'NOT_APPLICABLE', 'INSUFFICIENT_EVIDENCE'}
        for f in report.findings:
            self.assertIn(f.status, allowed_statuses)
            self.assertGreaterEqual(f.confidence, 0.0)
            self.assertLessEqual(f.confidence, 1.0)
            self.assertTrue(len(f.explanation) >= 10)
            self.assertTrue(len(f.recommendation) >= 10)

    def test_02_anti_hallucination_guardrail_demotion(self):
        """Verify that fabricated/unsupported evidence snippets are detected and demoted to INSUFFICIENT_EVIDENCE."""
        doc = self.db.query(Document).first()
        chunks = self.db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).all()

        # Fabricate an unsupported claim not present in the document
        fabricated_finding = {
            "control_id": "GV.SC-04",
            "control_title": "Third-Party Risk",
            "category": "GOVERN",
            "status": "PASS",
            "severity": "LOW",
            "confidence": 0.95,
            "explanation": "Claiming full compliance with fabricated SOC 2 audits.",
            "missing_requirements": [],
            "recommendation": "Continue annual audits.",
            "evidence": [
                {
                    "page_number": 99,
                    "section": "Imaginary Section",
                    "snippet": "All interstellar supply chain vendors must orbit Alpha Centauri quarterly.",
                    "confidence": 0.95,
                }
            ],
        }

        sanitized = ComplianceValidator.validate_and_sanitize_finding(fabricated_finding, chunks)
        # Must be demoted to INSUFFICIENT_EVIDENCE because snippet cannot be grounded in chunks
        self.assertEqual(sanitized.status, "INSUFFICIENT_EVIDENCE")
        self.assertEqual(len(sanitized.evidence), 0)
        self.assertIn("demoted to INSUFFICIENT_EVIDENCE", sanitized.explanation)

    def test_03_traceable_evidence_grounding(self):
        """Verify that legitimate PASS/PARTIAL findings contain traceable page/section evidence."""
        doc = self.db.query(Document).filter(Document.filename.like('%.pdf')).first()
        report_dict = analyze_document_compliance(
            db=self.db,
            document_id=doc.id,
            framework_code='NIST_CSF_2_0'
        )

        for finding in report_dict['findings']:
            if finding['status'] in ('PASS', 'PARTIAL'):
                self.assertGreater(len(finding['evidence']), 0, f"Finding {finding['control_id']} must have evidence")
                ev = finding['evidence'][0]
                self.assertIsNotNone(ev['page_number'])
                self.assertIsNotNone(ev['section'])
                self.assertTrue(len(ev['snippet']) > 10)

    def test_04_database_persistence_and_review_queue_linkage(self):
        """Verify findings and evidence are persisted to DB with reviewer_decision='PENDING'."""
        doc = self.db.query(Document).filter(Document.filename.like('%.pdf')).first()
        analyze_document_compliance(
            db=self.db,
            document_id=doc.id,
            framework_code='NIST_CSF_2_0'
        )

        db_findings = self.db.query(Finding).filter(Finding.document_id == doc.id).all()
        self.assertGreater(len(db_findings), 0)
        for f in db_findings:
            self.assertIn(f.reviewer_decision, ("PENDING", "APPROVED", "REJECTED", "MODIFIED", "REVIEWED"))
            self.assertIn(f.status, ('PASS', 'PARTIAL', 'FAIL', 'NOT_APPLICABLE', 'INSUFFICIENT_EVIDENCE'))

    def test_05_api_endpoints(self):
        """Test POST /api/analysis/run and GET /api/analysis/results/{document_id}."""
        doc = self.db.query(Document).first()

        # Run analysis via HTTP endpoint
        res_run = self.client.post('/api/analysis/run', json={
            'document_id': doc.id,
            'framework_code': 'DPDP_ACT_2023',
        })
        self.assertEqual(res_run.status_code, 200)
        data = res_run.json()
        self.assertEqual(data['document_id'], doc.id)
        self.assertIn('summary_counts', data)

        # Retrieve findings via GET endpoint
        res_get = self.client.get(f'/api/analysis/results/{doc.id}')
        self.assertEqual(res_get.status_code, 200)
        data_get = res_get.json()
        self.assertGreater(data_get['total_findings'], 0)


if __name__ == '__main__':
    unittest.main()
