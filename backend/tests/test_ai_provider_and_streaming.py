import json
import os
import sys
import unittest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

# Ensure backend directory is in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.main import app
from app.core.config import settings
from app.core.database import SessionLocal
from app.models.document import Document, DocumentChunk
from app.models.finding import Finding
from app.services import ai_provider
from app.services.compliance_analyzer import evaluate_control_compliance
from app.services.remediation_engine import generate_prescriptive_remediation_plan


class TestAIProviderAndStreaming(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.db = SessionLocal()

    @classmethod
    def tearDownClass(cls):
        ai_provider.update_ai_config({"provider": "auto"})
        cls.db.close()

    def test_01_ai_config_endpoints_mask_keys(self):
        """Verify GET and POST /api/ai/config work and never expose raw API keys."""
        resp = self.client.get("/api/ai/config")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("active_provider", data)
        self.assertIn("gemini_configured", data)
        self.assertIn("openai_configured", data)
        self.assertNotIn("GEMINI_API_KEY", data)
        self.assertNotIn("OPENAI_API_KEY", data)

        resp_update = self.client.post("/api/ai/config", json={"provider": "local"})
        self.assertEqual(resp_update.status_code, 200)
        self.assertEqual(resp_update.json()["config"]["active_provider"], "local")

        # Restore auto
        self.client.post("/api/ai/config", json={"provider": "auto"})

    def test_02_cloud_llm_evaluation_with_anti_hallucination_check(self):
        """Verify mocked Gemini structured JSON evaluation works and enforces verbatim evidence."""
        doc = self.db.query(Document).filter(Document.filename.like("%.pdf")).first()
        self.assertIsNotNone(doc)
        chunks = self.db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).all()
        self.assertGreater(len(chunks), 0)

        from app.models.compliance import Control
        ctrl = self.db.query(Control).first()
        self.assertIsNotNone(ctrl)

        real_snippet = chunks[0].content[:120]
        candidate_chunks = [{
            "chunk_id": chunks[0].id,
            "page_number": chunks[0].page_number,
            "section_title": chunks[0].section_title,
            "content": chunks[0].content,
            "similarity_score": 0.88,
        }]

        mocked_llm_json = {
            "status": "PASS",
            "severity": "LOW",
            "confidence": 0.91,
            "explanation": "Policy text explicitly covers this control with verifiable procedures.",
            "missing_requirements": [],
            "recommendation": "Continue periodic compliance verification.",
            "evidence": [
                {
                    "page_number": chunks[0].page_number,
                    "section": chunks[0].section_title or "General",
                    "snippet": real_snippet,
                    "confidence": 0.91,
                }
            ],
        }

        with patch("app.services.compliance_analyzer.resolve_provider", return_value="gemini"), \
             patch("app.services.compliance_analyzer.generate_structured_json", return_value=(mocked_llm_json, "gemini")):
            finding = evaluate_control_compliance(ctrl, candidate_chunks, chunks)
            self.assertEqual(finding.status, "PASS")
            self.assertEqual(finding.ai_provider, "gemini")
            self.assertEqual(len(finding.evidence), 1)

        # Now verify fabricated snippet from cloud LLM is still caught and demoted
        hallucinated_llm_json = {
            **mocked_llm_json,
            "evidence": [
                {
                    "page_number": 999,
                    "section": "Fake Section",
                    "snippet": "This completely fabricated clause does not exist anywhere in the policy document.",
                    "confidence": 0.99,
                }
            ],
        }
        with patch("app.services.compliance_analyzer.resolve_provider", return_value="openai"), \
             patch("app.services.compliance_analyzer.generate_structured_json", return_value=(hallucinated_llm_json, "openai")):
            finding_demoted = evaluate_control_compliance(ctrl, candidate_chunks, chunks)
            self.assertEqual(finding_demoted.status, "INSUFFICIENT_EVIDENCE")
            self.assertEqual(len(finding_demoted.evidence), 0)

    def test_03_context_aware_llm_remediation_runbook(self):
        """Verify LLM-generated remediation plan merges safely and falls back cleanly."""
        finding = self.db.query(Finding).filter(Finding.status.in_(("FAIL", "PARTIAL", "INSUFFICIENT_EVIDENCE"))).first()
        self.assertIsNotNone(finding)

        mocked_plan = {
            "title": "Enforce Hardware-Backed FIDO2 MFA Across Production",
            "problem_statement": "Single-factor admin paths were detected.",
            "recommended_action": "Deploy WebAuthn / FIDO2 conditional access policies.",
            "implementation_steps": "1. Audit IdP\n2. Enable FIDO2\n3. Block legacy auth\n4. Verify logs",
            "expected_outcome": "100% phishing-resistant MFA coverage.",
        }

        with patch("app.services.remediation_engine.resolve_provider", return_value="openai"), \
             patch("app.services.remediation_engine.generate_structured_json", return_value=(mocked_plan, "openai")):
            plan = generate_prescriptive_remediation_plan(finding)
            self.assertEqual(plan["title"], mocked_plan["title"])
            self.assertEqual(plan["expected_outcome"], mocked_plan["expected_outcome"])
            self.assertIn("1. Audit IdP", plan["implementation_steps"])

    def test_04_sse_streaming_analysis_endpoint(self):
        """Verify POST /api/analysis/stream emits start, control_done, and complete SSE events."""
        doc = self.db.query(Document).filter(Document.filename.like("%.pdf")).first()
        self.assertIsNotNone(doc)

        ai_provider.update_ai_config({"provider": "local"})
        try:
            with self.client.stream(
                "POST",
                "/api/analysis/stream",
                json={"document_id": doc.id, "framework_code": "DPDP_ACT_2023"},
            ) as resp:
                self.assertEqual(resp.status_code, 200)
                self.assertIn("text/event-stream", resp.headers.get("content-type", ""))

                events = []
                for line in resp.iter_lines():
                    if line and line.startswith("data:"):
                        payload = json.loads(line[5:].strip())
                        events.append(payload)

            event_types = [e.get("event") for e in events]
            self.assertIn("start", event_types)
            self.assertIn("control_done", event_types)
            self.assertEqual(event_types[-1], "complete")
            complete_report = events[-1]["report"]
            self.assertEqual(complete_report["document_id"], doc.id)
            self.assertGreater(complete_report["total_controls"], 0)
        finally:
            ai_provider.update_ai_config({"provider": "auto"})

    def test_05_transient_503_retry_recovers_without_fallback(self):
        """Verify transient 503 from cloud LLM retries and succeeds instead of immediately falling back."""
        req = MagicMock()
        resp_503 = MagicMock()
        resp_503.status_code = 503
        resp_200 = MagicMock()
        resp_200.status_code = 200
        resp_200.raise_for_status = MagicMock()
        resp_200.json.return_value = {
            "candidates": [{"content": {"parts": [{"text": '{"ok": true}'}]}}]
        }

        mock_client = MagicMock()
        mock_client.__enter__ = MagicMock(return_value=mock_client)
        mock_client.__exit__ = MagicMock(return_value=False)
        mock_client.post.side_effect = [resp_503, resp_200]

        with patch("app.services.ai_provider.resolve_provider", return_value="gemini"), \
             patch("app.services.ai_provider.httpx.Client", return_value=mock_client), \
             patch("app.services.ai_provider.time.sleep"):
            parsed, used = ai_provider.generate_structured_json("sys", "user")
            self.assertEqual(used, "gemini")
            self.assertEqual(parsed, {"ok": True})
            self.assertEqual(mock_client.post.call_count, 2)


if __name__ == "__main__":
    unittest.main()
