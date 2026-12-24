from typing import List, Optional, Dict, Any
from pydantic import BaseModel


class SeverityCount(BaseModel):
    critical: int
    high: int
    medium: int
    low: int


class FrameworkScore(BaseModel):
    id: int
    code: str
    name: str
    version: str
    score: int  # 0 to 100
    total_controls: int
    passed_controls: int
    partial_controls: int
    failed_controls: int
    insufficient_evidence: int


class FindingItem(BaseModel):
    id: int
    control_id: str
    control_title: str
    framework_code: str
    document_name: str
    status: str  # PASS, PARTIAL, FAIL, INSUFFICIENT_EVIDENCE, NOT_APPLICABLE
    severity: str  # LOW, MEDIUM, HIGH, CRITICAL
    risk_score: int
    confidence: float
    evidence_snippet: Optional[str] = None
    evidence_location: Optional[str] = None
    reviewer_decision: str


class RemediationTaskItem(BaseModel):
    id: int
    finding_id: int
    title: str
    priority: str
    status: str
    assigned_to: Optional[str] = None
    due_date: Optional[str] = None


class ComplianceTrendPoint(BaseModel):
    date: str
    score: int


class RiskDistribution(BaseModel):
    low_count: int       # risk score 0 - 24
    medium_count: int    # risk score 25 - 49
    high_count: int      # risk score 50 - 74
    critical_count: int  # risk score 75 - 100
    average_score: float
    max_score: int


class AttestationBreakdown(BaseModel):
    pending: int
    approved: int
    rejected: int
    modified: int
    reviewed: int


class CategoryScore(BaseModel):
    category: str
    total_controls: int
    passed_controls: int
    score: int  # 0 to 100


class EvidenceCorpusStats(BaseModel):
    total_documents: int
    total_chunks: int
    total_findings: int
    total_evidence_items: int
    latest_document_name: Optional[str] = None


class DashboardOverview(BaseModel):
    overall_compliance_score: int
    severity_breakdown: SeverityCount
    framework_scores: List[FrameworkScore]
    recent_findings: List[FindingItem]
    open_remediation_tasks: List[RemediationTaskItem]
    total_documents_analyzed: int
    compliance_trend: List[ComplianceTrendPoint]
    risk_distribution: Optional[RiskDistribution] = None
    attestation_breakdown: Optional[AttestationBreakdown] = None
    category_scores: Optional[List[CategoryScore]] = None
    corpus_stats: Optional[EvidenceCorpusStats] = None
    active_filters: Optional[Dict[str, Any]] = None
