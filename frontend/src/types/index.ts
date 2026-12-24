export type FindingStatus = 'PASS' | 'PARTIAL' | 'FAIL' | 'INSUFFICIENT_EVIDENCE' | 'NOT_APPLICABLE';
export type SeverityLevel = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
export type ReviewerDecision = 'PENDING' | 'APPROVED' | 'REJECTED' | 'MODIFIED' | 'REVIEWED';
export type TaskStatus = 'OPEN' | 'IN_PROGRESS' | 'COMPLETED' | 'VERIFIED';

export interface Framework {
  id: number;
  code: string;
  name: string;
  version: string;
  description: string;
  category: string;
  controls_count?: number;
  categories?: string[];
}

export interface RequirementItem {
  id: number;
  req_code: string;
  text: string;
  mandatory: boolean;
  created_at?: string;
}

export interface Control {
  id: number;
  framework_id: number;
  framework_code?: string;
  framework_name?: string;
  control_id: string;
  title: string;
  category: string;
  subcategory?: string;
  description: string;
  guidance?: string;
  requirements_count?: number;
  requirements?: RequirementItem[];
}

export interface EvidenceItem {
  id: number;
  page_number?: number | null;
  section?: string | null;
  snippet: string;
  confidence: number;
}

export interface RiskAssessmentData {
  likelihood: number;
  impact: number;
  control_gap: number;
  confidence: number;
  calculated_score: number;
  classification: SeverityLevel;
  rationale: string;
}

export interface RemediationTaskData {
  id: number;
  finding_id?: number;
  finding_title?: string;
  control_id?: string;
  control_title?: string;
  framework_code?: string;
  document_id?: number;
  document_filename?: string;
  title: string;
  problem_statement: string;
  recommended_action: string;
  implementation_steps: string;
  expected_outcome: string;
  priority: SeverityLevel;
  status: TaskStatus;
  assigned_to?: string | null;
  due_date?: string | null;
  evidence_count?: number;
  created_at?: string;
  updated_at?: string;
}

export interface ReviewLog {
  id: number;
  action: string;
  comments?: string;
  reviewer_name: string;
  created_at: string;
}

export interface FindingDetail {
  id: number;
  title: string;
  framework: string;
  framework_code: string;
  control_id: string;
  control_title: string;
  control_description: string;
  requirements: string[];
  document_name: string;
  status: FindingStatus;
  severity: SeverityLevel;
  risk_score: number;
  confidence: number;
  explanation: string;
  missing_requirements?: string;
  recommendation: string;
  reviewer_decision: ReviewerDecision;
  reviewer_comments?: string;
  evidence: EvidenceItem[];
  risk_assessment?: RiskAssessmentData;
  remediation_tasks: RemediationTaskData[];
  reviews: ReviewLog[];
  created_at: string;
}

export interface FindingSummaryItem {
  id: number;
  control_id: string;
  control_title: string;
  framework_code: string;
  document_name: string;
  title?: string;
  status: FindingStatus;
  severity: SeverityLevel;
  risk_score: number;
  confidence: number;
  evidence_snippet?: string;
  evidence_location?: string;
  explanation?: string;
  reviewer_decision: ReviewerDecision;
  created_at?: string;
}

export interface FrameworkScore {
  id: number;
  code: string;
  name: string;
  version: string;
  score: number;
  total_controls: number;
  passed_controls: number;
  partial_controls: number;
  failed_controls: number;
  insufficient_evidence: number;
}

export interface RiskDistribution {
  low_count: number;
  medium_count: number;
  high_count: number;
  critical_count: number;
  average_score: number;
  max_score: number;
}

export interface AttestationBreakdown {
  pending: number;
  approved: number;
  rejected: number;
  modified: number;
  reviewed: number;
}

export interface CategoryScore {
  category: string;
  total_controls: number;
  passed_controls: number;
  score: number;
}

export interface EvidenceCorpusStats {
  total_documents: number;
  total_chunks: number;
  total_findings: number;
  total_evidence_items: number;
  latest_document_name?: string;
}

export interface DashboardOverview {
  overall_compliance_score: number;
  severity_breakdown: {
    critical: number;
    high: number;
    medium: number;
    low: number;
  };
  framework_scores: FrameworkScore[];
  recent_findings: FindingSummaryItem[];
  open_remediation_tasks: RemediationTaskData[];
  total_documents_analyzed: number;
  compliance_trend: {
    date: string;
    score: number;
  }[];
  risk_distribution?: RiskDistribution;
  attestation_breakdown?: AttestationBreakdown;
  category_scores?: CategoryScore[];
  corpus_stats?: EvidenceCorpusStats;
  active_filters?: Record<string, any>;
}

export interface DocumentItem {
  id: number;
  filename: string;
  file_type: string;
  file_size: number;
  status: string;
  page_count: number;
  created_at: string;
  findings_count?: number;
  chunks_count?: number;
  sha256_hash?: string;
}

export interface AuditLogItem {
  id: number;
  user_name: string;
  user_role?: string;
  entity_type: string;
  entity_id?: string;
  action: string;
  details: string;
  ip_address?: string;
  created_at: string;
}

export interface ReportItem {
  id: number;
  title: string;
  framework_name: string;
  document_name?: string;
  status: string;
  compliance_score: number;
  file_path?: string;
  file_size?: number;
  summary?: string;
  report_hash?: string;
  created_at: string;
}
