"""
VeriDexa Phase 10 - Automated Unit & Integration Tests for Professional PDF Report Generation
"""

import os
import unittest
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import SessionLocal
from app.models.compliance import Framework, Control
from app.models.document import Document
from app.models.finding import Finding
from app.models.workflow import Report
from app.models.user import AuditLog
from app.services.report_generator import generate_compliance_pdf


class TestReportGeneration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.db = SessionLocal()

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_01_report_model_and_columns(self):
        """Test that Report model supports document_id, report_type, and nullable framework_id."""
        report = Report(
            title="Model Test Report",
            report_type="EXECUTIVE_AUDIT",
            status="COMPLETED",
            compliance_score=85,
        )
        self.db.add(report)
        self.db.commit()
        self.db.refresh(report)

        self.assertIsNotNone(report.id)
        self.assertIsNone(report.framework_id)
        self.assertIsNone(report.document_id)
        self.assertEqual(report.report_type, "EXECUTIVE_AUDIT")

        # Cleanup
        self.db.delete(report)
        self.db.commit()

    def test_02_pdf_generator_creates_valid_pdf(self):
        """Test that ReportLab engine creates a valid multi-page PDF binary with correct structure."""
        out_path = os.path.abspath("test_engine_output.pdf")
        try:
            meta = generate_compliance_pdf(
                db=self.db,
                output_path=out_path,
                title="Engine Test Compliance Report",
            )

            self.assertTrue(os.path.exists(out_path))
            self.assertGreater(meta["file_size"], 5000)
            self.assertIn("overall_score", meta)
            self.assertIn("report_hash", meta)

            with open(out_path, "rb") as f:
                header = f.read(10)
                self.assertTrue(header.startswith(b"%PDF-"), f"Expected %PDF- header, got: {header}")
        finally:
            if os.path.exists(out_path):
                os.remove(out_path)

    def test_03_pdf_generator_scoped_by_document_and_framework(self):
        """Test PDF generator with specific document and framework filters."""
        doc = self.db.query(Document).first()
        fw = self.db.query(Framework).filter(Framework.code == "NIST_CSF_2_0").first()
        if not doc or not fw:
            self.skipTest("Seeded document or NIST framework not found in database.")

        out_path = os.path.abspath("test_scoped_output.pdf")
        try:
            meta = generate_compliance_pdf(
                db=self.db,
                output_path=out_path,
                document_id=doc.id,
                framework_code=fw.code,
                title=f"Scoped Audit: {fw.name}",
            )

            self.assertTrue(os.path.exists(out_path))
            self.assertGreater(meta["file_size"], 4000)
            self.assertGreaterEqual(meta["evaluated_count"], 1)
        finally:
            if os.path.exists(out_path):
                os.remove(out_path)

    def test_04_api_generate_report_endpoint(self):
        """Test POST /api/reports/generate creates report entity, PDF file, and AuditLog entry."""
        res = self.client.post(
            "/api/reports/generate",
            json={
                "title": "API Verification Audit Attestation",
                "framework_code": "NIST_CSF_2_0",
            },
        )
        self.assertEqual(res.status_code, 201, res.text)
        data = res.json()

        self.assertIn("id", data)
        self.assertEqual(data["title"], "API Verification Audit Attestation")
        self.assertIn("file_size", data)
        self.assertGreater(data["file_size"], 5000)
        self.assertTrue(os.path.exists(data["file_path"]))

        # Verify Audit Log
        audit = (
            self.db.query(AuditLog)
            .filter(AuditLog.entity_type == "REPORT", AuditLog.entity_id == str(data["id"]))
            .first()
        )
        self.assertIsNotNone(audit)
        self.assertEqual(audit.action, "GENERATE_REPORT")

        # Cleanup generated file and record
        self.client.delete(f"/api/reports/{data['id']}")

    def test_05_api_list_reports(self):
        """Test GET /api/reports lists active reports with metadata."""
        # Create a report
        gen_res = self.client.post(
            "/api/reports/generate",
            json={"title": "Listing Test Report"},
        )
        rep_id = gen_res.json()["id"]

        try:
            list_res = self.client.get("/api/reports")
            self.assertEqual(list_res.status_code, 200)
            reports = list_res.json()
            self.assertIsInstance(reports, list)
            matching = [r for r in reports if r["id"] == rep_id]
            self.assertEqual(len(matching), 1)
            self.assertIn("compliance_score", matching[0])
            self.assertIn("file_size", matching[0])
        finally:
            self.client.delete(f"/api/reports/{rep_id}")

    def test_06_api_get_report_detail(self):
        """Test GET /api/reports/{id} returns full metadata."""
        gen_res = self.client.post(
            "/api/reports/generate",
            json={"title": "Detail Test Report"},
        )
        rep_id = gen_res.json()["id"]

        try:
            res = self.client.get(f"/api/reports/{rep_id}")
            self.assertEqual(res.status_code, 200)
            data = res.json()
            self.assertEqual(data["id"], rep_id)
            self.assertEqual(data["title"], "Detail Test Report")
        finally:
            self.client.delete(f"/api/reports/{rep_id}")

    def test_07_api_download_pdf_report(self):
        """Test GET /api/reports/{id}/download returns binary PDF stream with proper headers."""
        gen_res = self.client.post(
            "/api/reports/generate",
            json={"title": "Download Test Report"},
        )
        rep_id = gen_res.json()["id"]

        try:
            dl_res = self.client.get(f"/api/reports/{rep_id}/download")
            self.assertEqual(dl_res.status_code, 200)
            self.assertEqual(dl_res.headers["content-type"], "application/pdf")
            self.assertTrue(dl_res.content.startswith(b"%PDF-"))
            self.assertGreater(len(dl_res.content), 5000)
        finally:
            self.client.delete(f"/api/reports/{rep_id}")

    def test_08_api_delete_report(self):
        """Test DELETE /api/reports/{id} removes entity from database and cleans up disk."""
        gen_res = self.client.post(
            "/api/reports/generate",
            json={"title": "Deletion Test Report"},
        )
        data = gen_res.json()
        rep_id = data["id"]
        file_path = data["file_path"]

        self.assertTrue(os.path.exists(file_path))

        del_res = self.client.delete(f"/api/reports/{rep_id}")
        self.assertEqual(del_res.status_code, 200)

        # Confirm deleted from DB
        get_res = self.client.get(f"/api/reports/{rep_id}")
        self.assertEqual(get_res.status_code, 404)

        # Confirm file removed from disk
        self.assertFalse(os.path.exists(file_path))

    def test_09_download_nonexistent_report_404(self):
        """Test downloading a non-existent report returns 404 Not Found."""
        res = self.client.get("/api/reports/999999/download")
        self.assertEqual(res.status_code, 404)


if __name__ == "__main__":
    unittest.main()
