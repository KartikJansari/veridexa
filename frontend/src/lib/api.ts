const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  (process.env.NODE_ENV === 'production' ? '/api' : 'http://localhost:8000/api');

class ApiClient {
  async request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
    const headers: Record<string, string> = {};

    // Only set Content-Type to application/json if body is NOT FormData
    if (!(options.body instanceof FormData)) {
      headers['Content-Type'] = 'application/json';
    }

    if (options.headers) {
      Object.assign(headers, options.headers);
    }

    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      ...options,
      headers,
    });

    if (!response.ok) {
      let errorMessage = 'An error occurred';
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorData.message || errorMessage;
      } catch {
        errorMessage = response.statusText || errorMessage;
      }
      throw new Error(errorMessage);
    }

    return response.json();
  }

  // Dashboard
  async getDashboardOverview(params?: { document_id?: number; framework_code?: string }) {
    const searchParams = new URLSearchParams();
    if (params?.document_id) searchParams.append('document_id', params.document_id.toString());
    if (params?.framework_code) searchParams.append('framework_code', params.framework_code);
    const query = searchParams.toString() ? `?${searchParams.toString()}` : '';
    return this.request<any>(`/dashboard/overview${query}`);
  }

  // Documents
  async getDocuments() {
    return this.request<any[]>('/documents');
  }

  async getDocument(id: number | string) {
    return this.request<any>(`/documents/${id}`);
  }

  async uploadDocument(formData: FormData) {
    return this.request<any>('/documents/upload', {
      method: 'POST',
      body: formData,
    });
  }

  async deleteDocument(id: number | string) {
    return this.request<any>(`/documents/${id}`, {
      method: 'DELETE',
    });
  }

  // Frameworks & Controls
  async getFrameworks() {
    return this.request<any[]>('/frameworks');
  }

  async getFramework(id: number | string) {
    return this.request<any>(`/frameworks/${id}`);
  }

  async createFramework(data: { code: string; name: string; version?: string; description?: string; category?: string }) {
    return this.request<any>('/frameworks', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getControls(params?: { framework_id?: number; framework_code?: string; category?: string; search?: string }) {
    const searchParams = new URLSearchParams();
    if (params?.framework_id) searchParams.append('framework_id', params.framework_id.toString());
    if (params?.framework_code) searchParams.append('framework_code', params.framework_code);
    if (params?.category) searchParams.append('category', params.category);
    if (params?.search) searchParams.append('search', params.search);
    const query = searchParams.toString() ? `?${searchParams.toString()}` : '';
    return this.request<any[]>(`/controls${query}`);
  }

  async getControl(id: number | string) {
    return this.request<any>(`/controls/${id}`);
  }

  async createControl(data: any) {
    return this.request<any>('/controls', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  // Findings
  async getFindings(params?: { status?: string; severity?: string; framework_code?: string }) {
    const searchParams = new URLSearchParams();
    if (params?.status) searchParams.append('status', params.status);
    if (params?.severity) searchParams.append('severity', params.severity);
    if (params?.framework_code) searchParams.append('framework_code', params.framework_code);
    const query = searchParams.toString() ? `?${searchParams.toString()}` : '';
    return this.request<any[]>(`/findings${query}`);
  }

  async getFinding(id: number | string) {
    return this.request<any>(`/findings/${id}`);
  }

  // Remediation
  async getRemediationTasks(params?: { status?: string; priority?: string; assigned_to?: string; finding_id?: number }) {
    const searchParams = new URLSearchParams();
    if (params?.status) searchParams.append('status', params.status);
    if (params?.priority) searchParams.append('priority', params.priority);
    if (params?.assigned_to) searchParams.append('assigned_to', params.assigned_to);
    if (params?.finding_id) searchParams.append('finding_id', params.finding_id.toString());
    const query = searchParams.toString() ? `?${searchParams.toString()}` : '';
    return this.request<any[]>(`/remediation${query}`);
  }

  async getRemediationTask(id: number | string) {
    return this.request<any>(`/remediation/${id}`);
  }

  async generateRemediationTask(findingId: number | string, overrides?: any) {
    return this.request<any>(`/remediation/generate/${findingId}`, {
      method: 'POST',
      body: overrides ? JSON.stringify(overrides) : undefined,
    });
  }

  async generateAllRemediations(documentId: number | string) {
    return this.request<{ document_id: number; total_generated: number; task_ids: number[] }>(`/remediation/generate-all/${documentId}`, {
      method: 'POST',
    });
  }

  async createRemediationTask(data: {
    finding_id: number;
    title: string;
    problem_statement?: string;
    recommended_action?: string;
    implementation_steps?: string;
    expected_outcome?: string;
    priority?: string;
    status?: string;
    assigned_to?: string;
    due_date?: string;
  }) {
    return this.request<any>('/remediation', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async updateRemediationTask(
    id: number | string,
    data: {
      status?: string;
      assigned_to?: string;
      due_date?: string;
      priority?: string;
      title?: string;
      recommended_action?: string;
      implementation_steps?: string;
    }
  ) {
    return this.request<any>(`/remediation/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  async deleteRemediationTask(id: number | string) {
    return this.request<any>(`/remediation/${id}`, {
      method: 'DELETE',
    });
  }

  // Review Queue & Human Attestation
  async getReviewQueue(params?: { decision?: string; document_id?: number; framework_code?: string }) {
    const searchParams = new URLSearchParams();
    if (params?.decision) searchParams.append('decision', params.decision);
    if (params?.document_id) searchParams.append('document_id', params.document_id.toString());
    if (params?.framework_code) searchParams.append('framework_code', params.framework_code);
    const query = searchParams.toString() ? `?${searchParams.toString()}` : '';
    return this.request<any[]>(`/review-queue${query}`);
  }

  async submitReview(
    findingId: number | string,
    data: {
      action: 'APPROVE' | 'REJECT' | 'MODIFY' | 'MARK_REVIEWED';
      comments?: string;
      status_override?: string;
      severity_override?: string;
      risk_score_override?: number;
    }
  ) {
    return this.request<any>(`/review-queue/${findingId}`, {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getFindingReviews(findingId: number | string) {
    return this.request<{
      finding_id: number;
      current_decision: string;
      current_status: string;
      current_severity: string;
      reviews_count: number;
      history: any[];
    }>(`/findings/${findingId}/reviews`);
  }

  // Audit Trail
  async getAuditLogs(params?: { entity_type?: string; action?: string; search?: string; limit?: number; offset?: number }) {
    const searchParams = new URLSearchParams();
    if (params?.entity_type) searchParams.append('entity_type', params.entity_type);
    if (params?.action) searchParams.append('action', params.action);
    if (params?.search) searchParams.append('search', params.search);
    if (params?.limit) searchParams.append('limit', params.limit.toString());
    if (params?.offset) searchParams.append('offset', params.offset.toString());
    const query = searchParams.toString() ? `?${searchParams.toString()}` : '';
    return this.request<any[]>(`/audit-trail${query}`);
  }

  // Reports & PDF Attestation Engine
  async getReports() {
    return this.request<any[]>('/reports');
  }

  async getReport(id: number | string) {
    return this.request<any>(`/reports/${id}`);
  }

  async generateReport(data: { document_id?: number; framework_code?: string; framework_id?: number; title?: string }) {
    return this.request<any>('/reports/generate', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async deleteReport(id: number | string) {
    return this.request<any>(`/reports/${id}`, {
      method: 'DELETE',
    });
  }

  getReportDownloadUrl(id: number | string) {
    return `${API_BASE_URL}/reports/${id}/download`;
  }

  // RAG & Vector Retrieval
  async searchChunks(params: { query: string; document_id?: number; top_k?: number; min_score?: number }) {
    return this.request<{
      query: string;
      document_id?: number;
      results_count: number;
      results: any[];
    }>('/rag/search', {
      method: 'POST',
      body: JSON.stringify(params),
    });
  }

  async matchControlsToEvidence(params: { document_id: number; framework_code?: string }) {
    return this.request<{
      document_id: number;
      document_name: string;
      framework_code: string;
      total_controls: number;
      matched_controls: number;
      insufficient_controls: number;
      coverage_percentage: number;
      controls: any[];
    }>('/rag/match-controls', {
      method: 'POST',
      body: JSON.stringify(params),
    });
  }

  async embedAllDocuments() {
    return this.request<{ message: string; embedded_count: number }>('/rag/embed-all', {
      method: 'POST',
    });
  }

  // AI Compliance Analyzer
  async runComplianceAnalysis(params: { document_id: number; framework_code?: string }) {
    return this.request<{
      document_id: number;
      document_name: string;
      framework_code: string;
      timestamp: string;
      total_controls: number;
      summary_counts: Record<string, number>;
      findings: any[];
      ai_provider?: string;
    }>('/analysis/run', {
      method: 'POST',
      body: JSON.stringify(params),
    });
  }

  async streamComplianceAnalysis(
    params: { document_id: number; framework_code?: string },
    onEvent: (event: any) => void
  ): Promise<any> {
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      Accept: 'text/event-stream',
    };

    const response = await fetch(`${API_BASE_URL}/analysis/stream`, {
      method: 'POST',
      headers,
      body: JSON.stringify(params),
    });

    if (!response.ok) {
      let errorMessage = 'Streaming analysis failed';
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorData.message || errorMessage;
      } catch {
        errorMessage = response.statusText || errorMessage;
      }
      throw new Error(errorMessage);
    }

    if (!response.body) {
      throw new Error('Streaming response body is unavailable');
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let buffer = '';
    let finalReport: any = null;

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      const frames = buffer.split('\n\n');
      buffer = frames.pop() || '';

      for (const frame of frames) {
        const line = frame
          .split('\n')
          .find((l) => l.startsWith('data:'));
        if (!line) continue;
        const rawJson = line.slice(5).trim();
        if (!rawJson) continue;
        const parsed = JSON.parse(rawJson);
        if (parsed.event === 'error') {
          throw new Error(parsed.message || 'Analysis stream error');
        }
        onEvent(parsed);
        if (parsed.event === 'complete') {
          finalReport = parsed.report;
        }
      }
    }

    return finalReport;
  }

  async getAnalysisResults(documentId: number | string) {
    return this.request<{
      document_id: number;
      document_name: string;
      total_findings: number;
      summary_counts: Record<string, number>;
      findings: any[];
    }>(`/analysis/results/${documentId}`);
  }

  // Deterministic Risk Engine
  async calculateRisk(factors: { likelihood: number; impact: number; control_gap: number; confidence: number }) {
    return this.request<{
      likelihood: number;
      impact: number;
      control_gap: number;
      confidence: number;
      calculated_score: number;
      classification: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
      rationale: string;
    }>('/risk/calculate', {
      method: 'POST',
      body: JSON.stringify(factors),
    });
  }

  async assessFindingRisk(findingId: number | string, overrides?: any) {
    return this.request<any>(`/risk/assess-finding/${findingId}`, {
      method: 'POST',
      body: overrides ? JSON.stringify(overrides) : undefined,
    });
  }

  async assessDocumentRisk(documentId: number | string) {
    return this.request<any>(`/risk/assess-document/${documentId}`, {
      method: 'POST',
    });
  }

  async getRiskConfig() {
    return this.request<any>('/risk/config');
  }

  async updateRiskConfig(config: any) {
    return this.request<any>('/risk/config', {
      method: 'POST',
      body: JSON.stringify(config),
    });
  }

  async getAiConfig() {
    return this.request<{
      requested_provider: string;
      active_provider: string;
      fallback_active: boolean;
      gemini_configured: boolean;
      openai_configured: boolean;
      gemini_model: string;
      gemini_embedding_model: string;
      openai_model: string;
      openai_embedding_model: string;
      embedding_dimension: number;
    }>('/ai/config');
  }

  async updateAiConfig(config: {
    provider?: string;
    gemini_model?: string;
    gemini_embedding_model?: string;
    openai_model?: string;
    openai_embedding_model?: string;
  }) {
    return this.request<{ message: string; config: any }>('/ai/config', {
      method: 'POST',
      body: JSON.stringify(config),
    });
  }

  async getHealth() {
    return fetch('http://localhost:8000/health').then(res => res.json());
  }
}

export const api = new ApiClient();



