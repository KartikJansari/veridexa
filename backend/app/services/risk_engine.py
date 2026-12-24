from typing import Tuple, Dict, Any, Optional, List
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.models.finding import Finding, RiskAssessment
from app.models.compliance import Control


class RiskConfig(BaseModel):
    """Configurable parameters, factor weights, and classification cutoffs for the Risk Engine."""
    weight_gap: float = Field(default=0.80, ge=0.0, le=1.0, description="Weight of the control gap factor")
    weight_confidence: float = Field(default=0.20, ge=0.0, le=1.0, description="Weight of the confidence factor")
    critical_threshold: int = Field(default=75, ge=1, le=100, description="Minimum score for CRITICAL")
    high_threshold: int = Field(default=50, ge=1, le=99, description="Minimum score for HIGH")
    medium_threshold: int = Field(default=25, ge=1, le=98, description="Minimum score for MEDIUM")


# Global active risk engine configuration
active_risk_config = RiskConfig()


def get_active_risk_config() -> RiskConfig:
    return active_risk_config


def update_active_risk_config(new_config: Dict[str, Any]) -> RiskConfig:
    global active_risk_config
    active_risk_config = RiskConfig(**new_config)
    return active_risk_config


def derive_control_gap(
    status: str,
    missing_requirements_count: int = 0,
    total_requirements_count: int = 1
) -> float:
    """
    Deterministically maps compliance status and sub-requirement gap ratio to a normalized control gap G in [0.0, 1.0].
    """
    st = status.upper()
    if st == "FAIL":
        return 1.0
    elif st == "INSUFFICIENT_EVIDENCE":
        return 0.85
    elif st == "NOT_APPLICABLE":
        return 0.0
    elif st == "PASS":
        return 0.08  # Residual operational risk
    elif st == "PARTIAL":
        tot = max(1, total_requirements_count)
        missing_ratio = min(1.0, max(0.0, missing_requirements_count / tot))
        # Base partial gap is 0.35, scaling up to 0.75 based on missing sub-requirements
        return round(0.35 + 0.40 * missing_ratio, 3)
    return 0.50


def derive_inherent_likelihood_impact(
    category: str,
    control_id: str,
    severity_hint: Optional[str] = None
) -> Tuple[int, int]:
    """
    Derives baseline inherent Likelihood (1-5) and Impact (1-5) based on regulatory control domain.
    """
    cat = (category or "").upper()

    # Category domain profiles
    if any(k in cat for k in ("ACCESS", "PROTECT", "CRYPTO", "BREACH", "INCIDENT")):
        default_l, default_i = 4, 4
    elif any(k in cat for k in ("RECOVER", "RESILIENCE", "CONTINUITY")):
        default_l, default_i = 3, 5
    elif any(k in cat for k in ("PRIVACY", "CONSENT", "RIGHTS", "DPDP")):
        default_l, default_i = 4, 4
    elif any(k in cat for k in ("GOVERN", "LEGAL", "SUPPLY", "THIRD-PARTY")):
        default_l, default_i = 3, 4
    elif any(k in cat for k in ("DETECT", "MONITOR", "ASSET", "INVENTORY")):
        default_l, default_i = 3, 3
    else:
        default_l, default_i = 3, 3

    # Severity hint adjustments if provided
    if severity_hint:
        sh = severity_hint.upper()
        if sh == "CRITICAL":
            return max(default_l, 4), 5
        elif sh == "HIGH":
            return max(default_l, 4), max(default_i, 4)
        elif sh == "MEDIUM":
            return default_l, default_i
        elif sh == "LOW":
            return min(default_l, 2), min(default_i, 2)

    return default_l, default_i


def calculate_risk_score(
    likelihood: int,
    impact: int,
    control_gap: float,
    confidence: float,
    config: Optional[RiskConfig] = None,
) -> Tuple[int, str, str]:
    """
    Pure deterministic mathematical risk calculation. Independent of LLM.
    
    Formula:
        Inherent Risk = (Likelihood * Impact / 25) * 100
        Modulator     = (weight_gap * ControlGap) + (weight_conf * (0.7 + 0.3 * Confidence))
        Final Score   = clamp(round(Inherent Risk * Modulator), 0, 100)
    
    Returns:
        (calculated_score, classification, rationale_breakdown)
    """
    cfg = config or active_risk_config

    # Enforce input boundaries
    l_clamped = max(1, min(5, int(likelihood)))
    i_clamped = max(1, min(5, int(impact)))
    g_clamped = max(0.0, min(1.0, float(control_gap)))
    c_clamped = max(0.0, min(1.0, float(confidence)))

    # 1. Base Inherent Risk (0 to 100)
    inherent_risk = (l_clamped * i_clamped / 25.0) * 100.0

    # If control gap is strictly 0.0 (Not Applicable), risk score is 0
    if g_clamped == 0.0:
        score = 0
        classification = "LOW"
        rationale = (
            f"Deterministic Score: 0 (LOW). "
            f"Control is Not Applicable (Control Gap = 0.0). "
            f"Inherent Risk: (L={l_clamped} x I={i_clamped}) / 25 * 100 = {inherent_risk:.1f}."
        )
        return score, classification, rationale

    # 2. Risk Modulator
    # High gap strongly drives the score; confidence provides a calibrated certainty adjustment
    confidence_factor = 0.70 + 0.30 * c_clamped
    modulator = (cfg.weight_gap * g_clamped) + (cfg.weight_confidence * confidence_factor)

    # 3. Final Clamped Score (0 to 100)
    raw_score = inherent_risk * modulator
    score = max(0, min(100, int(round(raw_score))))

    # 4. Standard Classification Assignment
    if score >= cfg.critical_threshold:
        classification = "CRITICAL"
    elif score >= cfg.high_threshold:
        classification = "HIGH"
    elif score >= cfg.medium_threshold:
        classification = "MEDIUM"
    else:
        classification = "LOW"

    rationale = (
        f"Deterministic Score: {score} ({classification}). "
        f"Inherent Risk: (L={l_clamped} x I={i_clamped}) / 25 * 100 = {inherent_risk:.1f}. "
        f"Modulator: ({cfg.weight_gap:.2f} * Gap={g_clamped:.2f}) + ({cfg.weight_confidence:.2f} * ConfFactor={confidence_factor:.2f}) = {modulator:.3f}. "
        f"Raw: {raw_score:.2f} -> Bounded Score: {score}."
    )

    return score, classification, rationale


def assess_finding_risk(
    db: Session,
    finding_id: int,
    overrides: Optional[Dict[str, Any]] = None,
    config: Optional[RiskConfig] = None
) -> RiskAssessment:
    """
    Calculates and persists a deterministic RiskAssessment record for a finding.
    Synchronizes Finding.risk_score and Finding.severity.
    """
    finding = db.query(Finding).filter(Finding.id == finding_id).first()
    if not finding:
        raise ValueError(f"Finding with ID {finding_id} not found.")

    control = finding.control
    overrides = overrides or {}

    # Determine Likelihood and Impact
    if "likelihood" in overrides and "impact" in overrides:
        l = int(overrides["likelihood"])
        i = int(overrides["impact"])
    else:
        cat = control.category if control else "General"
        cid = control.control_id if control else "N/A"
        l, i = derive_inherent_likelihood_impact(cat, cid, finding.severity)

    # Determine Control Gap
    if "control_gap" in overrides:
        g = float(overrides["control_gap"])
    else:
        missing_count = len(finding.missing_requirements.split(";")) if finding.missing_requirements else 0
        total_count = len(control.requirements) if control and control.requirements else max(1, missing_count)
        g = derive_control_gap(finding.status, missing_count, total_count)

    # Determine Confidence
    if "confidence" in overrides:
        c = float(overrides["confidence"])
    else:
        c = finding.confidence if finding.confidence > 0 else 0.5

    # Compute Deterministic Score
    score, classification, rationale = calculate_risk_score(
        likelihood=l,
        impact=i,
        control_gap=g,
        confidence=c,
        config=config
    )

    # Synchronize Finding entity
    finding.risk_score = score
    finding.severity = classification

    # Upsert RiskAssessment record
    risk_rec = db.query(RiskAssessment).filter(RiskAssessment.finding_id == finding.id).first()
    if not risk_rec:
        risk_rec = RiskAssessment(
            finding_id=finding.id,
            likelihood=l,
            impact=i,
            control_gap=g,
            confidence=c,
            calculated_score=score,
            classification=classification,
            rationale=rationale,
        )
        db.add(risk_rec)
    else:
        risk_rec.likelihood = l
        risk_rec.impact = i
        risk_rec.control_gap = g
        risk_rec.confidence = c
        risk_rec.calculated_score = score
        risk_rec.classification = classification
        risk_rec.rationale = rationale

    db.commit()
    db.refresh(risk_rec)
    return risk_rec


def batch_assess_document_findings(
    db: Session,
    document_id: int,
    config: Optional[RiskConfig] = None
) -> List[Dict[str, Any]]:
    """
    Recalculates and stores deterministic risk scores for all findings associated with a document.
    """
    findings = db.query(Finding).filter(Finding.document_id == document_id).all()
    results = []
    for f in findings:
        risk_rec = assess_finding_risk(db, f.id, config=config)
        results.append({
            "finding_id": f.id,
            "control_id": f.control.control_id if f.control else "N/A",
            "title": f.title,
            "likelihood": risk_rec.likelihood,
            "impact": risk_rec.impact,
            "control_gap": risk_rec.control_gap,
            "confidence": risk_rec.confidence,
            "calculated_score": risk_rec.calculated_score,
            "classification": risk_rec.classification,
            "rationale": risk_rec.rationale,
        })
    return results
