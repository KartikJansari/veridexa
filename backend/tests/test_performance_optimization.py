import os
import sys
import time
import sqlite3
import unittest

# Ensure backend directory is in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal


class TestPerformanceOptimization(unittest.TestCase):
    """
    Performance Benchmarking & Database Index Verification Suite:
    - Verifies 21 custom B-Tree performance indexes are active in sqlite_master
    - Benchmarks core REST API endpoints against 150ms SLA targets
    - Benchmarks repeated indexed queries for sub-50ms execution
    - Benchmarks vector embedding retrieval (RAG semantic search) for sub-100ms SLA
    """

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.db = SessionLocal()

        # Database path
        db_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "veridexa.db"))
        cls.db_path = db_path

        # Expected 21 custom query-optimization indexes
        cls.expected_custom_indexes = {
            "idx_findings_control_id",
            "idx_findings_document_id",
            "idx_findings_status",
            "idx_findings_severity",
            "idx_findings_reviewer_decision",
            "idx_findings_created_at",
            "idx_chunks_document_id",
            "idx_chunks_chunk_index",
            "idx_evidence_finding_id",
            "idx_evidence_document_id",
            "idx_remediation_finding_id",
            "idx_remediation_status",
            "idx_remediation_priority",
            "idx_reviews_finding_id",
            "idx_reviews_created_at",
            "idx_audit_entity_type",
            "idx_audit_action",
            "idx_audit_created_at",
            "idx_reports_created_at",
            "idx_reports_framework_id",
            "idx_reports_document_id",
        }

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    # --- 1. Database Index Integrity Verification ---
    def test_database_indexes_integrity(self):
        """Verify that all 21 custom performance indexes are registered and active in sqlite_master."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name, tbl_name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%';")
        active_indexes = {row[0]: row[1] for row in cursor.fetchall()}
        conn.close()

        # Check each expected index exists
        missing_indexes = []
        for expected_idx in self.expected_custom_indexes:
            if expected_idx not in active_indexes:
                missing_indexes.append(expected_idx)

        self.assertEqual(
            len(missing_indexes),
            0,
            f"Missing required database indexes: {missing_indexes}",
        )
        self.assertGreaterEqual(len(active_indexes), 21)

    # --- 2. API Endpoints Latency Benchmarks ---
    def _benchmark_endpoint(self, path: str, max_latency_ms: float = 150.0):
        """Helper to measure round-trip latency and assert within target SLA."""
        start_time = time.perf_counter()
        response = self.client.get(path)
        duration_ms = (time.perf_counter() - start_time) * 1000.0

        self.assertEqual(response.status_code, 200, f"Endpoint {path} failed with status {response.status_code}")
        self.assertLess(
            duration_ms,
            max_latency_ms,
            f"Endpoint {path} latency {duration_ms:.2f}ms exceeded target SLA of {max_latency_ms:.2f}ms",
        )
        return duration_ms

    def test_health_endpoint_latency(self):
        """Verify /health returns in under 50ms."""
        duration_ms = self._benchmark_endpoint("/health", max_latency_ms=50.0)
        self.assertLess(duration_ms, 50.0)

    def test_dashboard_overview_latency(self):
        """Verify /api/dashboard/overview aggregates metrics within 150ms."""
        duration_ms = self._benchmark_endpoint("/api/dashboard/overview", max_latency_ms=150.0)
        self.assertLess(duration_ms, 150.0)

    def test_frameworks_latency(self):
        """Verify /api/frameworks returns within 100ms."""
        duration_ms = self._benchmark_endpoint("/api/frameworks", max_latency_ms=100.0)
        self.assertLess(duration_ms, 100.0)

    def test_controls_latency(self):
        """Verify /api/controls returns within 150ms."""
        duration_ms = self._benchmark_endpoint("/api/controls", max_latency_ms=150.0)
        self.assertLess(duration_ms, 150.0)

    def test_findings_latency(self):
        """Verify /api/findings returns within 150ms."""
        duration_ms = self._benchmark_endpoint("/api/findings", max_latency_ms=150.0)
        self.assertLess(duration_ms, 150.0)

    def test_review_queue_latency(self):
        """Verify /api/review-queue returns within 150ms."""
        duration_ms = self._benchmark_endpoint("/api/review-queue", max_latency_ms=150.0)
        self.assertLess(duration_ms, 150.0)

    def test_remediation_tasks_latency(self):
        """Verify /api/remediation returns within 150ms."""
        duration_ms = self._benchmark_endpoint("/api/remediation", max_latency_ms=150.0)
        self.assertLess(duration_ms, 150.0)

    def test_reports_latency(self):
        """Verify /api/reports returns within 150ms."""
        duration_ms = self._benchmark_endpoint("/api/reports", max_latency_ms=150.0)
        self.assertLess(duration_ms, 150.0)

    def test_documents_latency(self):
        """Verify /api/documents returns within 100ms."""
        duration_ms = self._benchmark_endpoint("/api/documents", max_latency_ms=100.0)
        self.assertLess(duration_ms, 100.0)

    # --- 3. Repeated Query Performance on Indexed Columns ---
    def test_repeated_query_index_efficiency(self):
        """Verify 10 repeated indexed queries average under 50ms."""
        latencies = []
        for _ in range(10):
            start = time.perf_counter()
            resp = self.client.get("/api/findings?status=FAIL&severity=HIGH")
            latencies.append((time.perf_counter() - start) * 1000.0)
            self.assertEqual(resp.status_code, 200)

        avg_latency = sum(latencies) / len(latencies)
        self.assertLess(
            avg_latency,
            50.0,
            f"Average indexed query latency {avg_latency:.2f}ms exceeded target 50ms",
        )

    # --- 4. Vector RAG Retrieval Latency Benchmark ---
    def test_rag_semantic_search_latency(self):
        """Verify vector semantic retrieval responds in under 100ms."""
        payload = {
            "query": "multi-factor authentication access control credential policy",
            "top_k": 5,
            "min_score": 0.2,
        }
        start = time.perf_counter()
        response = self.client.post("/api/rag/search", json=payload)
        duration_ms = (time.perf_counter() - start) * 1000.0

        self.assertEqual(response.status_code, 200)
        self.assertLess(
            duration_ms,
            100.0,
            f"RAG search latency {duration_ms:.2f}ms exceeded SLA of 100ms",
        )
        data = response.json()
        self.assertIn("results", data)

    # --- 5. Bulk Audit Trail Query Performance ---
    def test_audit_trail_indexed_filter_performance(self):
        """Verify indexed filtering on audit trail returns within 100ms."""
        start = time.perf_counter()
        response = self.client.get("/api/audit-trail?entity_type=FINDING")
        duration_ms = (time.perf_counter() - start) * 1000.0

        self.assertEqual(response.status_code, 200)
        self.assertLess(
            duration_ms,
            100.0,
            f"Audit query latency {duration_ms:.2f}ms exceeded SLA of 100ms",
        )


if __name__ == "__main__":
    unittest.main()
