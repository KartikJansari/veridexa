import os
import sys
import unittest
import numpy as np

# Ensure backend directory is in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.core.database import SessionLocal
from app.models.document import Document, DocumentChunk
from app.models.compliance import Framework, Control
from app.services.rag_engine import (
    embedding_engine,
    embed_document_chunks,
    embed_all_unembedded_chunks,
    semantic_search,
    match_controls_to_document,
    EMBEDDING_DIM,
)


class TestRAGPipeline(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.db = SessionLocal()
        embed_all_unembedded_chunks(cls.db)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_01_embedding_dimension_and_normalization(self):
        sample_texts = [
            "All administrative accounts must enforce Multi-Factor Authentication (MFA).",
            "Personal data breach must be reported to the DPB within 72 hours.",
            "AES-256 encryption at rest and TLS 1.3 in transit across all environments.",
            "",
        ]

        for text in sample_texts:
            vec = embedding_engine.embed_text(text)
            self.assertEqual(len(vec), EMBEDDING_DIM)
            if text:
                norm = float(np.linalg.norm(np.array(vec, dtype=np.float32)))
                self.assertAlmostEqual(norm, 1.0, places=4, msg=f"Failed norm for: {text}")
            else:
                self.assertEqual(sum(vec), 0.0)

    def test_02_semantic_similarity_discriminative_power(self):
        doc_text = "Mandatory Multi-Factor Authentication (MFA) via FIDO2 hardware tokens or authenticator apps for all corporate logins."
        query_match = "Is MFA required for user authentication and access control?"
        query_diff = "Agricultural water management and irrigation canal maintenance procedures."

        vec_doc = embedding_engine.embed_text(doc_text)
        vec_query_match = embedding_engine.embed_text(query_match)
        vec_query_diff = embedding_engine.embed_text(query_diff)

        sim_match = embedding_engine.cosine_similarity(vec_doc, vec_query_match)
        sim_diff = embedding_engine.cosine_similarity(vec_doc, vec_query_diff)

        self.assertGreater(sim_match, 0.40, f"Expected high similarity for matching query, got {sim_match}")
        self.assertLess(sim_diff, 0.25, f"Expected low similarity for unrelated query, got {sim_diff}")
        self.assertGreater(sim_match, sim_diff + 0.20, "Expected clear margin between matching and unrelated text")

    def test_03_document_chunks_embedding_persistence(self):
        doc = self.db.query(Document).filter(Document.page_count > 0).first()
        self.assertIsNotNone(doc, "Database should contain at least one document for testing")

        embed_count = embed_document_chunks(self.db, doc.id)
        self.assertGreater(embed_count, 0)

        chunks = self.db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).all()
        for chunk in chunks:
            self.assertIsNotNone(chunk.embedding_json)
            self.assertTrue(len(chunk.embedding_json) > 100)

    def test_04_semantic_search_retrieval_quality(self):
        results = semantic_search(
            db=self.db,
            query="multi-factor authentication MFA access control",
            top_k=3,
            min_score=0.20,
        )

        self.assertGreater(len(results), 0, "Should retrieve at least one chunk for access control query")
        top = results[0]
        self.assertIn("page_number", top)
        self.assertIn("section_title", top)
        self.assertIn("similarity_score", top)
        self.assertIn("content", top)
        self.assertGreaterEqual(top["similarity_score"], 0.20)

        # Check sorting order is descending
        scores = [r["similarity_score"] for r in results]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_05_control_to_evidence_matching_grounding(self):
        doc = self.db.query(Document).filter(Document.filename.like("%.pdf")).first()
        self.assertIsNotNone(doc, "Should have a PDF document to test")

        match_results = match_controls_to_document(
            db=self.db,
            document_id=doc.id,
            framework_code="NIST_CSF_2_0",
        )

        self.assertEqual(match_results["document_id"], doc.id)
        self.assertEqual(match_results["framework_code"], "NIST_CSF_2_0")
        self.assertGreater(match_results["total_controls"], 0)

        statuses = {c["evidence_status"] for c in match_results["controls"]}
        valid_statuses = {"STRONG EVIDENCE", "PARTIAL EVIDENCE", "INSUFFICIENT EVIDENCE"}
        self.assertTrue(statuses.issubset(valid_statuses))

        for c in match_results["controls"]:
            if c["evidence_status"] in ("STRONG EVIDENCE", "PARTIAL EVIDENCE"):
                self.assertIsNotNone(c["matched_chunk"], f"Matched control {c['control_id']} must provide chunk evidence")
                self.assertIsNotNone(c["matched_chunk"]["page_number"], "Evidence must cite page number")
            else:
                self.assertIsNone(c["matched_chunk"], f"Insufficient evidence control {c['control_id']} must not have matched chunk")

    def test_06_dpdp_privacy_retrieval(self):
        doc = self.db.query(Document).first()
        dpdp_matches = match_controls_to_document(
            db=self.db,
            document_id=doc.id,
            framework_code="DPDP_ACT_2023",
        )

        self.assertGreater(dpdp_matches["total_controls"], 0)
        self.assertIn("controls", dpdp_matches)


if __name__ == "__main__":
    unittest.main()
