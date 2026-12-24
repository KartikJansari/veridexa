import os
import sys
import unittest
import io

# Ensure backend directory is in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal
from app.models.finding import Finding
from app.services.document_parser import sanitize_filename, validate_file_metadata
from fastapi import HTTPException


class TestSecurityValidation(unittest.TestCase):
    """
    Comprehensive Security Validation Test Suite for VeriDexa API:
    - HTTP Security Headers (nosniff, DENY, XSS protection, Referrer, Permissions)
    - Centralized Error Envelopes (404, 422 standard JSON structure)
    - Open-Workspace Human Review Attestation
    - Path Traversal & Filename Sanitization
    - File Extension Restrictions & Upload Validation
    - SQL Injection Resilience on Query Parameters
    - XSS Payload Safe Ingestion & Storage
    """

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.db = SessionLocal()

        # Get a sample finding for review testing
        cls.sample_finding = cls.db.query(Finding).first()

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    # --- 1. Security Headers ---
    def test_security_headers_present_on_health(self):
        """Verify standard enterprise security headers are injected into API responses."""
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)

        headers = response.headers
        self.assertEqual(headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(headers.get("X-Frame-Options"), "DENY")
        self.assertEqual(headers.get("X-XSS-Protection"), "1; mode=block")
        self.assertEqual(headers.get("Referrer-Policy"), "strict-origin-when-cross-origin")
        self.assertIn("geolocation=()", headers.get("Permissions-Policy", ""))

    def test_security_headers_present_on_api_endpoints(self):
        """Verify security headers are applied to authenticated API routes."""
        response = self.client.get("/api/dashboard/overview")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(response.headers.get("X-Frame-Options"), "DENY")

    # --- 2. Centralized Error Envelope Handlers ---
    def test_centralized_http_exception_envelope(self):
        """Verify HTTPException produces structured JSON error envelope with error: True."""
        response = self.client.get("/api/documents/999999999")
        self.assertEqual(response.status_code, 404)
        data = response.json()
        self.assertTrue(data.get("error"))
        self.assertEqual(data.get("status_code"), 404)
        self.assertIn("message", data)
        self.assertIn("detail", data)

    def test_centralized_validation_error_envelope(self):
        """Verify RequestValidationError produces structured 422 error envelope with detailed loc."""
        response = self.client.get("/api/audit-trail?limit=notanint")
        self.assertEqual(response.status_code, 422)
        data = response.json()
        self.assertTrue(data.get("error"))
        self.assertEqual(data.get("status_code"), 422)
        self.assertIn("message", data)
        self.assertIsInstance(data.get("detail"), list)
        self.assertTrue(len(data["detail"]) > 0)

    # --- 3. Open-Workspace Review Attestation ---
    def test_open_workspace_allowed_to_submit_reviews(self):
        """Verify workspace operator is permitted to review findings directly."""
        if not self.sample_finding:
            self.skipTest("No finding available in database to test review submission.")

        payload = {
            "action": "APPROVE",
            "comments": "Authorized approval via open workspace.",
        }
        response = self.client.post(
            f"/api/review-queue/{self.sample_finding.id}",
            json=payload,
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data.get("decision"), "APPROVED")
        self.assertEqual(data.get("action"), "APPROVE")

    # --- 5. Path Traversal & Filename Sanitization ---
    def test_filename_sanitization_strips_path_traversal(self):
        """Verify sanitize_filename strips directory traversal sequences and unsafe characters."""
        test_cases = [
            ("../../etc/passwd", "passwd"),
            ("..\\..\\windows\\system32\\cmd.exe", "cmd.exe"),
            ("../../../../var/log/audit.log", "audit.log"),
            ("safe_document.pdf", "safe_document.pdf"),
            ("My Document (Final) [2026]!.pdf", "My_Document__Final___2026__.pdf"),
            ("", "unnamed_document.txt"),
        ]
        for raw, expected in test_cases:
            cleaned = sanitize_filename(raw)
            self.assertNotIn("..", cleaned)
            self.assertNotIn("/", cleaned)
            self.assertNotIn("\\", cleaned)
            self.assertEqual(cleaned, expected)

    def test_upload_endpoint_sanitizes_path_traversal(self):
        """Verify upload endpoint neutralizes path traversal filenames in multipart uploads."""
        file_content = b"VeriDexa Compliance Path Traversal Security Test Content"
        file = io.BytesIO(file_content)
        malicious_filename = "../../../traversal_test.txt"

        response = self.client.post(
            "/api/documents/upload",
            files={"file": (malicious_filename, file, "text/plain")},
        )
        self.assertEqual(response.status_code, 201)
        data = response.json()
        # Ensure stored filename has no traversal sequences
        self.assertNotIn("..", data["filename"])
        self.assertNotIn("/", data["filename"])
        self.assertEqual(data["filename"], "traversal_test.txt")

    # --- 6. File Format & Extension Validation ---
    def test_unsupported_file_extensions_rejected(self):
        """Verify dangerous or unallowed file extensions are rejected with 400 Bad Request."""
        dangerous_extensions = [
            "malware.exe",
            "exploit.sh",
            "script.bat",
            "trojan.bin",
            "backdoor.py",
            "payload.js",
        ]
        for filename in dangerous_extensions:
            with self.assertRaises(HTTPException) as ctx:
                validate_file_metadata(filename, 1024)
            self.assertEqual(ctx.exception.status_code, 400)
            self.assertIn("Unsupported file format", ctx.exception.detail)

    def test_supported_file_extensions_accepted(self):
        """Verify allowed formats (.pdf, .docx, .txt) pass metadata validation."""
        valid_files = ["policy.pdf", "controls.docx", "evidence.txt"]
        for filename in valid_files:
            ext = validate_file_metadata(filename, 1024)
            self.assertIn(ext, ["pdf", "docx", "txt"])

    # --- 7. SQL Injection Resilience ---
    def test_sql_injection_resilience_findings_filters(self):
        """Verify SQL injection payloads in query parameters do not execute or corrupt database."""
        sqli_payloads = [
            "' OR '1'='1",
            "'; DROP TABLE findings; --",
            "1' UNION SELECT * FROM users --",
            "' OR 1=1 ORDER BY id DESC --",
        ]
        for payload in sqli_payloads:
            response = self.client.get(f"/api/findings?status={payload}")
            self.assertEqual(response.status_code, 200)
            data = response.json()
            # Returns valid JSON list (empty since no finding has that literal status)
            self.assertIsInstance(data, list)

        # Confirm findings table was not dropped or modified
        db_count = self.db.query(Finding).count()
        self.assertGreater(db_count, 0)

    def test_sql_injection_resilience_controls_endpoint(self):
        """Verify SQL injection payload in control filters is safely parameterized."""
        payload = "1' OR 'a'='a"
        response = self.client.get(f"/api/controls?framework_code={payload}")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIsInstance(data, list)

    # --- 8. XSS Sanitization & Safe Handling ---
    def test_xss_payload_safely_stored_and_rendered(self):
        """Verify stored XSS payloads in reviewer comments are safely handled without execution."""
        if not self.sample_finding:
            self.skipTest("No finding available to test XSS storage.")

        xss_payload = "<script>alert('XSS_AUDIT_EXPLOIT');</script><img src=x onerror=alert(1)>"
        payload = {
            "action": "MODIFY",
            "comments": xss_payload,
            "status_override": "FAIL",
            "severity_override": "HIGH",
            "risk_score_override": 85,
        }

        response = self.client.post(
            f"/api/review-queue/{self.sample_finding.id}",
            json=payload,
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data.get("action"), "MODIFY")

        # Verify review history also returns it safely as literal string
        history_resp = self.client.get(f"/api/findings/{self.sample_finding.id}/reviews")
        self.assertEqual(history_resp.status_code, 200)
        history_data = history_resp.json()
        self.assertTrue(len(history_data["history"]) > 0)
        self.assertTrue(any(h["comments"] == xss_payload for h in history_data["history"]))


if __name__ == "__main__":
    unittest.main()
