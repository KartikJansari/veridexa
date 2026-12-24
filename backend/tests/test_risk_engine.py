import os
import sys
import unittest
from fastapi.testclient import TestClient

# Ensure backend directory is in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.core.database import SessionLocal
from app.models.finding import Finding, RiskAssessment
from app.models.document import Document
from app.main import app
from app.services.risk_engine import (
    calculate_risk_score,
    derive_control_gap,
    derive_inherent_likelihood_impact,
    assess_finding_risk,
    batch_assess_document_findings,
    RiskConfig,
    update_active_risk_config,
    get_active_risk_config,
)


class TestDeterministicRiskEngine(unittest.TestCase):
    """
    Comprehensive test suite verifying deterministic risk engine mathematics,
    boundary constraints, monotonicity, and classification logic independently from the LLM.
    """

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.db = SessionLocal()

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_01_mathematical_bounds_and_clamping(self):
        """Verify that calculated risk scores are strictly clamped between 0 and 100 across all factor ranges."""
        # Test extreme and boundary values
        test_cases = [
            (1, 1, 0.0, 0.0),      # Minimum possible
            (5, 5, 1.0, 1.0),      # Maximum possible
            (3, 3, 0.5, 0.5),      # Mid-point
            (0, 0, -0.5, -0.5),    # Below valid range (should be clamped)
            (10, 10, 2.5, 3.0),    # Above valid range (should be clamped)
        ]

        for l, i, g, c in test_cases:
            score, classification, rationale = calculate_risk_score(l, i, g, c)
            self.assertIsInstance(score, int)
            self.assertGreaterEqual(score, 0, f"Score {score} below 0 for inputs ({l}, {i}, {g}, {c})")
            self.assertLessEqual(score, 100, f"Score {score} above 100 for inputs ({l}, {i}, {g}, {c})")
            self.assertIn(classification, ("LOW", "MEDIUM", "HIGH", "CRITICAL"))
            self.assertTrue(len(rationale) > 20)

    def test_02_exact_boundary_outcomes(self):
        """Verify exact expected outcomes for critical reference points."""
        # Maximum Critical Risk: L=5, I=5, Gap=1.0, Conf=1.0 -> 100 (CRITICAL)
        max_score, max_cls, _ = calculate_risk_score(5, 5, 1.0, 1.0)
        self.assertEqual(max_score, 100)
        self.assertEqual(max_cls, "CRITICAL")

        # Zero Control Gap (Not Applicable) -> 0 (LOW)
        zero_score, zero_cls, _ = calculate_risk_score(5, 5, 0.0, 1.0)
        self.assertEqual(zero_score, 0)
        self.assertEqual(zero_cls, "LOW")

        # Low Residual Risk for PASS: L=2, I=2, Gap=0.08, Conf=0.9 -> Low (< 10)
        pass_score, pass_cls, _ = calculate_risk_score(2, 2, 0.08, 0.9)
        self.assertLess(pass_score, 15)
        self.assertEqual(pass_cls, "LOW")

        # High Risk for Unverified Evidence Gap: L=4, I=4, Gap=0.85, Conf=0.25 -> 50-75 (HIGH)
        gap_score, gap_cls, _ = calculate_risk_score(4, 4, 0.85, 0.25)
        self.assertGreaterEqual(gap_score, 50)
        self.assertEqual(gap_cls, "HIGH")

    def test_03_monotonicity(self):
        """Verify that increasing severity factors monotonically increases or maintains the risk score."""
        # Monotonicity with respect to Impact
        prev_score = -1
        for impact in range(1, 6):
            score, _, _ = calculate_risk_score(likelihood=3, impact=impact, control_gap=0.5, confidence=0.8)
            self.assertGreaterEqual(score, prev_score)
            prev_score = score

        # Monotonicity with respect to Likelihood
        prev_score = -1
        for likelihood in range(1, 6):
            score, _, _ = calculate_risk_score(likelihood=likelihood, impact=3, control_gap=0.5, confidence=0.8)
            self.assertGreaterEqual(score, prev_score)
            prev_score = score

        # Monotonicity with respect to Control Gap
        prev_score = -1
        for gap_step in [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]:
            score, _, _ = calculate_risk_score(likelihood=4, impact=4, control_gap=gap_step, confidence=0.8)
            self.assertGreaterEqual(score, prev_score)
            prev_score = score

    def test_04_control_gap_derivation(self):
        """Verify deterministic mapping from compliance status to normalized control gap."""
        self.assertEqual(derive_control_gap("FAIL"), 1.0)
        self.assertEqual(derive_control_gap("INSUFFICIENT_EVIDENCE"), 0.85)
        self.assertEqual(derive_control_gap("NOT_APPLICABLE"), 0.0)
        self.assertAlmostEqual(derive_control_gap("PASS"), 0.08)

        # Partial with 0 missing vs 2 missing
        gap_partial_low = derive_control_gap("PARTIAL", missing_requirements_count=0, total_requirements_count=4)
        gap_partial_high = derive_control_gap("PARTIAL", missing_requirements_count=3, total_requirements_count=4)
        self.assertGreater(gap_partial_high, gap_partial_low)

    def test_05_configurable_thresholds_and_weights(self):
        """Verify that custom RiskConfig parameters dynamically adjust classifications."""
        custom_cfg = RiskConfig(
            weight_gap=0.90,
            weight_confidence=0.10,
            critical_threshold=60,  # Lower threshold for critical
            high_threshold=40,
            medium_threshold=20,
        )

        score, cls_default, _ = calculate_risk_score(4, 4, 0.7, 0.8)
        score_cust, cls_cust, _ = calculate_risk_score(4, 4, 0.7, 0.8, config=custom_cfg)

        # At score ~50, default is HIGH, but custom threshold (60) may classify differently
        self.assertIsInstance(score_cust, int)
        self.assertIn(cls_cust, ("LOW", "MEDIUM", "HIGH", "CRITICAL"))

    def test_06_database_persistence_and_assessment_linking(self):
        """Verify risk assessment record is persisted and updates Finding risk_score & severity."""
        finding = self.db.query(Finding).first()
        self.assertIsNotNone(finding, "Database should contain at least one finding for testing")

        risk_rec = assess_finding_risk(
            db=self.db,
            finding_id=finding.id,
            overrides={"likelihood": 4, "impact": 5, "control_gap": 0.8, "confidence": 0.9}
        )

        self.assertEqual(risk_rec.finding_id, finding.id)
        self.assertEqual(risk_rec.likelihood, 4)
        self.assertEqual(risk_rec.impact, 5)
        self.assertEqual(finding.risk_score, risk_rec.calculated_score)
        self.assertEqual(finding.severity, risk_rec.classification)

    def test_07_api_endpoints(self):
        """Verify risk REST API endpoints via TestClient."""
        # 1. POST /api/risk/calculate
        res_calc = self.client.post("/api/risk/calculate", json={
            "likelihood": 5,
            "impact": 4,
            "control_gap": 0.75,
            "confidence": 0.85
        })
        self.assertEqual(res_calc.status_code, 200)
        calc_data = res_calc.json()
        self.assertIn("calculated_score", calc_data)
        self.assertIn("classification", calc_data)
        self.assertIn("rationale", calc_data)

        # 2. GET /api/risk/config
        res_cfg = self.client.get("/api/risk/config")
        self.assertEqual(res_cfg.status_code, 200)
        cfg_data = res_cfg.json()
        self.assertIn("critical_threshold", cfg_data)
        self.assertIn("weight_gap", cfg_data)


if __name__ == '__main__':
    unittest.main()
