import json
import re
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional, Literal, Tuple, Iterator
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.models.document import Document, DocumentChunk
from app.models.compliance import Framework, Control, Requirement
from app.models.finding import Finding, Evidence
from app.models.user import AuditLog
from app.services.ai_provider import generate_embeddings_batch, generate_structured_json, resolve_provider
from app.services.rag_engine import semantic_search, embed_document_chunks
from app.services.risk_engine import assess_finding_risk

# --- PYDANTIC VALIDATION CONTRACTS FOR STRUCTURED JSON OUTPUT ---

ComplianceStatus = Literal["PASS", "PARTIAL", "FAIL", "NOT_APPLICABLE", "INSUFFICIENT_EVIDENCE"]
SeverityLevel = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]


class EvidenceItem(BaseModel):
    page_number: Optional[int] = None
    section: Optional[str] = "General Section"
    snippet: str = Field(min_length=5, description="Exact text excerpt extracted from document")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence score 0.0 to 1.0")


class FindingSchema(BaseModel):
    id: Optional[int] = None
    control_id: str = Field(description="Official regulatory control ID, e.g. PR.AA-01, DPDP-SEC-6")
    control_title: str
    category: str
    status: ComplianceStatus
    severity: SeverityLevel
    risk_score: Optional[int] = None
    confidence: float = Field(ge=0.0, le=1.0)
    explanation: str = Field(min_length=10, description="Detailed reasoning grounded in evidence")
    missing_requirements: List[str] = Field(default_factory=list)
    recommendation: str = Field(min_length=10, description="Actionable remediation steps")
    evidence: List[EvidenceItem] = Field(default_factory=list)
    ai_provider: Optional[str] = None

    @field_validator("status")
    @classmethod
    def validate_status_values(cls, v: str) -> str:
        allowed = {"PASS", "PARTIAL", "FAIL", "NOT_APPLICABLE", "INSUFFICIENT_EVIDENCE"}
        if v not in allowed:
            raise ValueError(f"Status '{v}' is not valid. Allowed: {allowed}")
        return v


class AnalysisRunReport(BaseModel):
    document_id: int
    document_name: str
    framework_code: str
    timestamp: str
    total_controls: int
    summary_counts: Dict[str, int]
    findings: List[FindingSchema]
    ai_provider: str = "local"


# --- ANTI-HALLUCINATION & TRACEABILITY VALIDATOR ---

class ComplianceValidator:
    """
    Validates every AI-generated finding before database persistence.
    Enforces strict evidence grounding and anti-hallucination guardrails:
    1. Schema conformance (Pydantic).
    2. Evidence snippet verification against actual document text chunks.
    3. Mandatory demotion to INSUFFICIENT_EVIDENCE if citations are ungrounded or absent.
    """

    @staticmethod
    def verify_snippet_in_chunks(snippet: str, document_chunks: List[DocumentChunk]) -> Tuple[bool, Optional[int], Optional[str]]:
        """
        Verify that a cited snippet actually exists in one of the document chunks.
        Returns (is_verified, verified_page, verified_section).
        """
        if not snippet or not snippet.strip():
            return False, None, None

        clean_snippet = re.sub(r'\s+', ' ', snippet.lower().strip())
        # Check normalized substring
        for chunk in document_chunks:
            clean_chunk = re.sub(r'\s+', ' ', chunk.content.lower())
            # Check direct inclusion of first 60 chars or significant phrase
            core_phrase = clean_snippet[:80] if len(clean_snippet) > 80 else clean_snippet
            if core_phrase in clean_chunk:
                return True, chunk.page_number, chunk.section_title or "General Section"

        return False, None, None

    @classmethod
    def validate_and_sanitize_finding(
        cls,
        finding_data: Dict[str, Any],
        document_chunks: List[DocumentChunk]
    ) -> FindingSchema:
        """
        Validates raw dictionary into FindingSchema, testing evidence grounding.
        If PASS or PARTIAL lacks verified evidence, it is automatically demoted to INSUFFICIENT_EVIDENCE.
        """
        # 1. Pydantic validation
        finding = FindingSchema(**finding_data)

        # 2. Traceability validation for positive/partial compliance claims
        if finding.status in ("PASS", "PARTIAL"):
            verified_evidence: List[EvidenceItem] = []
            for ev in finding.evidence:
                verified, page, sec = cls.verify_snippet_in_chunks(ev.snippet, document_chunks)
                if verified:
                    verified_evidence.append(EvidenceItem(
                        page_number=page or ev.page_number,
                        section=sec or ev.section,
                        snippet=ev.snippet,
                        confidence=ev.confidence,
                    ))

            # Anti-hallucination guardrail: demote if evidence cannot be grounded in source chunks
            if not verified_evidence:
                finding = FindingSchema(
                    control_id=finding.control_id,
                    control_title=finding.control_title,
                    category=finding.category,
                    status="INSUFFICIENT_EVIDENCE",
                    severity="HIGH" if finding.severity in ("HIGH", "CRITICAL") else "MEDIUM",
                    confidence=0.15,
                    explanation=(
                        f"Initial {finding.status} evaluation was demoted to INSUFFICIENT_EVIDENCE: "
                        f"The cited policy text could not be traceably grounded in document chunks."
                    ),
                    missing_requirements=finding.missing_requirements or ["Traceable operational evidence in document corpus"],
                    recommendation=f"Provide verified operational artifacts demonstrating compliance for {finding.control_id}.",
                    evidence=[]
                )
            else:
                finding.evidence = verified_evidence

        # 3. For INSUFFICIENT_EVIDENCE, ensure clear explanation
        elif finding.status == "INSUFFICIENT_EVIDENCE":
            if not finding.missing_requirements:
                finding.missing_requirements = ["Documentary evidence or explicit policy statements in target corpus"]

        return finding


# --- AI COMPLIANCE ANALYZER ENGINE ---

def _evaluate_control_with_llm(
    control: Control,
    candidate_chunks: List[Dict[str, Any]],
    document_chunks: List[DocumentChunk],
) -> Optional[FindingSchema]:
    """
    Evaluate a compliance control against candidate document chunks using the configured LLM.
    Returns None if no cloud LLM is active or if the LLM response fails validation.
    """
    if resolve_provider() == "local" or not candidate_chunks:
        return None

    requirements_text = "\n".join(
        f"- {r.text}" for r in control.requirements
    ) or "- Demonstrate documented policy and operational controls."

    excerpts_text = "\n\n".join(
        f"[Excerpt {idx + 1} | Page {c.get('page_number')} | Section: {c.get('section_title')} | Similarity: {c.get('similarity_score')}]\n{c.get('content')}"
        for idx, c in enumerate(candidate_chunks[:3])
    )

    system_prompt = (
        "You are an enterprise GRC compliance auditor. Evaluate ONLY against the provided policy excerpts.\n"
        "Never fabricate evidence. Any snippet in 'evidence' MUST be copied VERBATIM as a contiguous substring "
        "from one of the provided excerpts. If the excerpts do not prove compliance, use 'PARTIAL', 'FAIL', or "
        "'INSUFFICIENT_EVIDENCE'. Return strictly a single JSON object with keys: "
        "status ('PASS'|'PARTIAL'|'FAIL'|'NOT_APPLICABLE'|'INSUFFICIENT_EVIDENCE'), "
        "severity ('LOW'|'MEDIUM'|'HIGH'|'CRITICAL'), confidence (0.0-1.0), "
        "explanation (string >= 10 chars), missing_requirements (array of strings), "
        "recommendation (string >= 10 chars), evidence (array of {page_number, section, snippet, confidence})."
    )

    user_prompt = (
        f"Control ID: {control.control_id}\n"
        f"Control Title: {control.title}\n"
        f"Category: {control.category}\n"
        f"Description: {control.description}\n"
        f"Audit Guidance: {control.guidance or 'N/A'}\n"
        f"Sub-Requirements:\n{requirements_text}\n\n"
        f"Retrieved Policy Excerpts:\n{excerpts_text}\n\n"
        "Respond with JSON only."
    )

    parsed, used_provider = generate_structured_json(system_prompt, user_prompt, temperature=0.1)
    if not parsed:
        return None

    try:
        raw_evidence = parsed.get("evidence") or []
        normalized_evidence = []
        if isinstance(raw_evidence, list):
            for ev in raw_evidence:
                if not isinstance(ev, dict) or not ev.get("snippet"):
                    continue
                normalized_evidence.append({
                    "page_number": ev.get("page_number"),
                    "section": ev.get("section") or "General Section",
                    "snippet": str(ev["snippet"]).strip(),
                    "confidence": max(0.0, min(1.0, float(ev.get("confidence", 0.8)))),
                })

        raw_finding = {
            "control_id": control.control_id,
            "control_title": control.title,
            "category": control.category,
            "status": str(parsed.get("status", "INSUFFICIENT_EVIDENCE")).upper(),
            "severity": str(parsed.get("severity", "MEDIUM")).upper(),
            "confidence": max(0.0, min(1.0, float(parsed.get("confidence", 0.7)))),
            "explanation": str(parsed.get("explanation") or f"Evaluated {control.control_id} against retrieved policy excerpts."),
            "missing_requirements": [str(x) for x in (parsed.get("missing_requirements") or [])],
            "recommendation": str(parsed.get("recommendation") or f"Maintain or strengthen policy controls for {control.control_id}."),
            "evidence": normalized_evidence,
            "ai_provider": used_provider,
        }
        return ComplianceValidator.validate_and_sanitize_finding(raw_finding, document_chunks)
    except Exception:
        return None


def evaluate_control_compliance(
    control: Control,
    candidate_chunks: List[Dict[str, Any]],
    document_chunks: List[DocumentChunk]
) -> FindingSchema:
    """
    Evaluates compliance of a single control against candidate document chunks.
    Uses configured cloud LLM when available, with strict anti-hallucination verification
    and deterministic local fallback.
    """
    if not candidate_chunks:
        raw_finding = {
            "control_id": control.control_id,
            "control_title": control.title,
            "category": control.category,
            "status": "INSUFFICIENT_EVIDENCE",
            "severity": "HIGH",
            "confidence": 0.1,
            "explanation": f"No relevant document sections found for control {control.control_id} ({control.title}). Zero hallucination enforced.",
            "missing_requirements": [r.text for r in control.requirements] or ["Verified policy or operational procedure"],
            "recommendation": f"Incorporate formal policy and standard operating procedures for {control.control_id} ({control.title}).",
            "evidence": [],
            "ai_provider": resolve_provider(),
        }
        return ComplianceValidator.validate_and_sanitize_finding(raw_finding, document_chunks)

    llm_finding = _evaluate_control_with_llm(control, candidate_chunks, document_chunks)
    if llm_finding is not None:
        return llm_finding

    best_chunk = candidate_chunks[0]
    best_score = best_chunk.get("similarity_score", 0.0)

    # If top similarity score is below RAG floor, strictly INSUFFICIENT_EVIDENCE
    if best_score < 0.28:
        raw_finding = {
            "control_id": control.control_id,
            "control_title": control.title,
            "category": control.category,
            "status": "INSUFFICIENT_EVIDENCE",
            "severity": "HIGH",
            "confidence": round(best_score, 3),
            "explanation": (
                f"Document evidence for control {control.control_id} is insufficient. "
                f"Top semantic match score ({best_score:.2f}) falls below the required confidence threshold (0.28). "
                f"No verified statements address the control requirements."
            ),
            "missing_requirements": [r.text for r in control.requirements],
            "recommendation": f"Publish formal operational documentation addressing {control.control_id} ({control.title}).",
            "evidence": [],
        }
        return ComplianceValidator.validate_and_sanitize_finding(raw_finding, document_chunks)

    # Combine text from top 2 chunks for deep requirement analysis
    combined_evidence_text = " ".join(c["content"] for c in candidate_chunks[:2]).lower()

    # Check for Scope / Not-Applicable keywords
    na_patterns = [
        "not applicable", "out of scope", "does not process", "no physical data center",
        "no children personal data", "excluded from scope"
    ]
    is_na = any(p in combined_evidence_text for p in na_patterns)
    if is_na and "child" in control.title.lower():
        raw_finding = {
            "control_id": control.control_id,
            "control_title": control.title,
            "category": control.category,
            "status": "NOT_APPLICABLE",
            "severity": "LOW",
            "confidence": 0.90,
            "explanation": f"Document explicitly declares this operational domain out of scope for {control.control_id}.",
            "missing_requirements": [],
            "recommendation": "Maintain annual review of operational scope exclusions.",
            "evidence": [
                {
                    "page_number": best_chunk.get("page_number"),
                    "section": best_chunk.get("section_title"),
                    "snippet": best_chunk.get("content")[:250],
                    "confidence": best_score,
                }
            ],
        }
        return ComplianceValidator.validate_and_sanitize_finding(raw_finding, document_chunks)

    # Check for domain-scoped contradictions or non-compliance (FAIL)
    control_context = f"{control.control_id} {control.title} {control.category} {control.description}".lower()
    scoped_fail_rules = [
        (["exempted from mfa", "mfa is optional", "passwords need not be rotated"], ("mfa", "identity", "access", "password", "authentication", "pr.aa")),
        (["breaches will not be reported", "no breach notification"], ("breach", "incident", "reporting", "rs.co", "dpdp-sec-8.6")),
        (["no audit log retained", "logging disabled"], ("monitoring", "telemetry", "siem", "audit", "log", "de.cm")),
        (["encryption disabled", "plaintext storage"], ("encryption", "cryptograph", "at rest", "in transit", "pr.ds", "safeguard", "dpdp-sec-8.5")),
    ]
    has_fail = any(
        any(scope in control_context for scope in scopes)
        and any(fp in combined_evidence_text for fp in patterns)
        for patterns, scopes in scoped_fail_rules
    )

    # Requirement-by-requirement evaluation
    missing_reqs = []
    satisfied_reqs = []

    for req in control.requirements:
        req_clean = req.text.lower()
        # Key terms from requirement
        terms = [w for w in re.findall(r'\w+', req_clean) if len(w) > 4 and w not in ("shall", "should", "ensure", "under", "where")]
        matches = sum(1 for t in terms if t in combined_evidence_text)
        match_ratio = matches / len(terms) if terms else 0.5

        if match_ratio >= 0.40:
            satisfied_reqs.append(req.text)
        else:
            missing_reqs.append(req.text)

    # Determination logic
    if has_fail:
        status = "FAIL"
        severity = "CRITICAL"
        confidence = 0.85
        explanation = (
            f"Document contains explicit non-compliant exemptions or contradictions for control {control.control_id}. "
            f"Evidence indicates practices that violate regulatory mandates."
        )
        recommendation = f"Immediately eliminate non-compliant policy exemptions and enforce mandatory controls for {control.control_id}."
    elif len(satisfied_reqs) == len(control.requirements) and best_score >= 0.48:
        status = "PASS"
        severity = "LOW"
        confidence = round(min(0.95, best_score + 0.35), 2)
        explanation = (
            f"All mandatory sub-requirements for {control.control_id} ({control.title}) are traceably "
            f"evidenced in Section '{best_chunk.get('section_title')}' (Page {best_chunk.get('page_number')})."
        )
        recommendation = f"Maintain continuous monitoring and periodic audits for {control.control_id}."
    elif len(satisfied_reqs) > 0 or (best_score >= 0.35 and not missing_reqs):
        status = "PARTIAL"
        severity = "MEDIUM" if len(missing_reqs) <= 1 else "HIGH"
        confidence = round(min(0.85, best_score + 0.20), 2)
        explanation = (
            f"Partial evidence identified for {control.control_id}. Core policy exists in Section "
            f"'{best_chunk.get('section_title')}', but {len(missing_reqs)} specific statutory/operational sub-requirements remain unaddressed."
        )
        recommendation = f"Update documentation to explicitly address missing requirements: {'; '.join(missing_reqs[:2])}."
    else:
        status = "INSUFFICIENT_EVIDENCE"
        severity = "HIGH"
        confidence = 0.25
        explanation = (
            f"Relevant keywords were detected, but substantive procedural evidence for {control.control_id} is missing. "
            f"Zero hallucination policy marks this control as unverified."
        )
        recommendation = f"Develop and upload operational SOPs providing unambiguous evidence for {control.control_id}."

    # Build evidence items
    evidence_items = []
    if status in ("PASS", "PARTIAL", "FAIL"):
        evidence_items.append({
            "page_number": best_chunk.get("page_number"),
            "section": best_chunk.get("section_title"),
            "snippet": best_chunk.get("content")[:350],
            "confidence": best_score,
        })

    raw_finding = {
        "control_id": control.control_id,
        "control_title": control.title,
        "category": control.category,
        "status": status,
        "severity": severity,
        "confidence": confidence,
        "explanation": explanation,
        "missing_requirements": missing_reqs,
        "recommendation": recommendation,
        "evidence": evidence_items,
    }

    return ComplianceValidator.validate_and_sanitize_finding(raw_finding, document_chunks)


def analyze_document_compliance_stream(
    db: Session,
    document_id: int,
    framework_code: Optional[str] = None
) -> Iterator[Dict[str, Any]]:
    """
    Executes end-to-end AI Compliance Analysis as a streaming event generator
    for real-time SSE progress updates while persisting validated findings.
    """
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise ValueError(f"Document with ID {document_id} not found.")

    document_chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == document_id).all()
    if not document_chunks:
        raise ValueError(f"Document '{doc.filename}' has no parsed chunks.")

    control_query = db.query(Control)
    if framework_code and framework_code != "ALL":
        control_query = control_query.join(Framework).filter(Framework.code == framework_code)

    controls = control_query.all()
    if not controls:
        raise ValueError(f"No controls found for framework '{framework_code}'.")

    active_provider = resolve_provider()
    total_controls = len(controls)
    yield {
        "event": "start",
        "document_id": doc.id,
        "document_name": doc.filename,
        "framework_code": framework_code or "ALL",
        "total_controls": total_controls,
        "ai_provider": active_provider,
    }

    if active_provider != "local":
        yield {
            "event": "embedding",
            "message": f"Synchronizing {len(document_chunks)} document chunk embeddings via {active_provider.upper()}...",
        }
        embed_document_chunks(db, doc.id)
        db.expire_all()
        document_chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == document_id).all()

    # Pre-compute control search embeddings in a single batch when using a cloud provider
    precomputed_control_chunks: Dict[int, List[Dict[str, Any]]] = {}
    if active_provider != "local" and controls:
        import numpy as np
        control_queries = [
            f"{ctrl.title}. {ctrl.description}. {ctrl.guidance or ''} " + " ".join(r.text for r in ctrl.requirements)
            for ctrl in controls
        ]
        query_vecs, _ = generate_embeddings_batch(control_queries)
        if query_vecs and len(query_vecs) == len(controls):
            chunk_vectors = []
            for ch in document_chunks:
                if ch.embedding_json:
                    try:
                        chunk_vectors.append((ch, np.array(json.loads(ch.embedding_json), dtype=np.float32)))
                    except Exception:
                        continue
            for ctrl, qvec in zip(controls, query_vecs):
                q_np = np.array(qvec, dtype=np.float32)
                scored: List[Dict[str, Any]] = []
                for ch, c_np in chunk_vectors:
                    if c_np.shape != q_np.shape:
                        continue
                    sim = max(0.0, min(1.0, float(np.dot(q_np, c_np))))
                    if sim >= 0.15:
                        scored.append({
                            "chunk_id": ch.id,
                            "document_id": ch.document_id,
                            "document_name": doc.filename,
                            "chunk_index": ch.chunk_index,
                            "page_number": ch.page_number,
                            "section_title": ch.section_title or "General Section",
                            "content": ch.content,
                            "snippet": ch.content[:300] + ("..." if len(ch.content) > 300 else ""),
                            "similarity_score": round(sim, 4),
                            "token_count": ch.token_count,
                        })
                scored.sort(key=lambda x: x["similarity_score"], reverse=True)
                precomputed_control_chunks[ctrl.id] = scored[:3]

    findings_list: List[FindingSchema] = []
    counts = {
        "PASS": 0,
        "PARTIAL": 0,
        "FAIL": 0,
        "NOT_APPLICABLE": 0,
        "INSUFFICIENT_EVIDENCE": 0,
    }

    for idx, ctrl in enumerate(controls, start=1):
        yield {
            "event": "control_start",
            "index": idx,
            "total": total_controls,
            "control_id": ctrl.control_id,
            "control_title": ctrl.title,
        }

        if ctrl.id in precomputed_control_chunks:
            candidate_chunks = precomputed_control_chunks[ctrl.id]
        else:
            req_texts = " ".join(r.text for r in ctrl.requirements)
            search_query = f"{ctrl.title}. {ctrl.description}. {ctrl.guidance or ''} {req_texts}"
            candidate_chunks = semantic_search(
                db=db,
                query=search_query,
                document_id=document_id,
                top_k=3,
                min_score=0.15,
            )

        finding = evaluate_control_compliance(ctrl, candidate_chunks, document_chunks)
        if not finding.ai_provider:
            finding.ai_provider = active_provider
        counts[finding.status] = counts.get(finding.status, 0) + 1

        db_finding = db.query(Finding).filter(
            Finding.document_id == doc.id,
            Finding.control_id == ctrl.id,
        ).first()

        if not db_finding:
            db_finding = Finding(
                control_id=ctrl.id,
                document_id=doc.id,
                title=f"{ctrl.control_id} - {ctrl.title}",
                status=finding.status,
                severity=finding.severity,
                risk_score=50,
                confidence=finding.confidence,
                explanation=finding.explanation,
                missing_requirements="; ".join(finding.missing_requirements) if finding.missing_requirements else None,
                recommendation=finding.recommendation,
                reviewer_decision="PENDING",
            )
            db.add(db_finding)
            db.commit()
            db.refresh(db_finding)
        else:
            db_finding.status = finding.status
            db_finding.confidence = finding.confidence
            db_finding.explanation = finding.explanation
            db_finding.missing_requirements = "; ".join(finding.missing_requirements) if finding.missing_requirements else None
            db_finding.recommendation = finding.recommendation
            db_finding.reviewer_decision = "PENDING"
            db.query(Evidence).filter(Evidence.finding_id == db_finding.id).delete()
            db.commit()
            db.refresh(db_finding)

        try:
            risk_rec = assess_finding_risk(db, db_finding.id)
            finding.severity = risk_rec.classification
            finding.risk_score = risk_rec.calculated_score
        except Exception as e:
            print(f"Warning: Risk assessment calculation failed for finding {db_finding.id}: {e}")
            finding.risk_score = db_finding.risk_score

        finding.id = db_finding.id
        findings_list.append(finding)

        for ev in finding.evidence:
            db_ev = Evidence(
                finding_id=db_finding.id,
                document_id=doc.id,
                page_number=ev.page_number,
                section=ev.section,
                snippet=ev.snippet,
                confidence=ev.confidence,
            )
            db.add(db_ev)
        db.commit()

        yield {
            "event": "control_done",
            "index": idx,
            "total": total_controls,
            "percent": round((idx / total_controls) * 100),
            "finding": finding.model_dump(),
            "summary_counts": dict(counts),
        }

    db.add(AuditLog(
        entity_type="ANALYSIS",
        entity_id=str(doc.id),
        action="RUN_ANALYSIS",
        details=(
            f"AI Compliance Analysis ({active_provider}) completed for '{doc.filename}' against '{framework_code or 'ALL'}'. "
            f"Results: {counts['PASS']} PASS, {counts['PARTIAL']} PARTIAL, {counts['FAIL']} FAIL, "
            f"{counts['NOT_APPLICABLE']} N/A, {counts['INSUFFICIENT_EVIDENCE']} INSUFFICIENT EVIDENCE."
        ),
    ))
    db.commit()

    report = AnalysisRunReport(
        document_id=doc.id,
        document_name=doc.filename,
        framework_code=framework_code or "ALL",
        timestamp=datetime.now(timezone.utc).isoformat(),
        total_controls=total_controls,
        summary_counts=counts,
        findings=findings_list,
        ai_provider=active_provider,
    )

    yield {
        "event": "complete",
        "report": report.model_dump(),
    }


def analyze_document_compliance(
    db: Session,
    document_id: int,
    framework_code: Optional[str] = None
) -> Dict[str, Any]:
    """
    Executes end-to-end AI Compliance Analysis for a document against specified framework controls.
    Persists validated findings to database and returns structured JSON report.
    """
    final_report: Optional[Dict[str, Any]] = None
    for event in analyze_document_compliance_stream(db, document_id, framework_code):
        if event.get("event") == "complete":
            final_report = event["report"]
    if final_report is None:
        raise RuntimeError("Analysis stream completed without producing a report.")
    return final_report
