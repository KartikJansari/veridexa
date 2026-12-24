# VeriDexa System Architecture

> **Comprehensive Technical Architecture Specification**
>
> *Evidence-to-Control Traceability &bull; Deterministic Risk &bull; Zero Hallucination Design*

---

## 1. Architectural Philosophy

VeriDexa is engineered around four non-negotiable architectural tenets:

1. **Evidence-Grounded Findings (Anti-Hallucination)**:
   Compliance findings must never be invented or assumed. Findings are strictly synthesized from parsed document chunks with explicit page numbers, section headers, and verifiable quotes. If relevant policy text does not exist or has insufficient semantic similarity ($s < 0.30$), the system strictly flags the control as `INSUFFICIENT_EVIDENCE`.

2. **Deterministic Risk Layer Separated from LLMs**:
   LLMs are prone to score drift and non-repeatability. In VeriDexa, the AI is solely responsible for semantic interpretation and gap identification. The resulting risk scores ($0–100$) and severity classifications (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) are computed by a deterministic mathematical formula based on configurable weights and thresholds.

3. **Human-in-the-Loop Attestation**:
   AI outputs are treated as recommendations, not authoritative legal certs. Human reviewers (Auditors, Compliance Officers) retain final decision authority (`APPROVE`, `REJECT`, `MODIFY`, `MARK_REVIEWED`). Any override triggers an immutable audit log entry.

4. **Defense-in-Depth Security**:
   The platform implements enterprise security headers (`nosniff`, `DENY`, XSS protection), parameterized SQL queries to eliminate injection vulnerabilities, strict file upload validation, path traversal neutralization, and role-based access control (RBAC).

---

## 2. Relational Database Schema & Entity Relationships

VeriDexa utilizes SQLAlchemy 2.0 with 13 core models and 36 active B-Tree database indexes:

```
+-----------------------------------------------------------------------------------+
|                                 RELATIONAL ERD                                    |
+-----------------------------------------------------------------------------------+

     +------------+            +--------------------+
     |   Users    |<---------->|     AuditLogs      |
     +------------+            +--------------------+
           ^
           |
           +----------------------------------+
           |                                  |
           v                                  v
     +------------+                    +--------------+
     | Documents  |<---------\         |   Reviews    |
     +------------+          |         +--------------+
           |                 |                ^
           v                 |                |
  +-----------------+        |                |
  | DocumentChunks  |        |                |
  +-----------------+        |                |
                             v                |
     +------------+    +-----------+          |
     | Frameworks |--->| Findings  |----------+
     +------------+    +-----------+
           |                 |
           v                 +----------------+----------------+
     +------------+          |                |                |
     |  Controls  |          v                v                v
     +------------+    +-----------+   +--------------+  +-------------+
           |           | Evidence  |   |RiskAssessment|  | Remediation |
           v           +-----------+   +--------------+  +-------------+
     +------------+
     |Requirements|
     +------------+
```

### Table Specifications:
- **`users`**: Enterprise actors (`admin`, `auditor`, `compliance_officer`, `viewer`) with Bcrypt password hashing.
- **`frameworks`**: Top-level standards (e.g. `NIST_CSF_2_0`, `DPDP_ACT_2023`).
- **`controls`**: Specific actionable controls indexed by category and control ID.
- **`requirements`**: Sub-requirements linked to controls with `is_mandatory` flags.
- **`documents`**: Ingested policies with SHA-256 fingerprint, file size, and status.
- **`document_chunks`**: Hierarchically partitioned text chunks with page citations and 384-d vector embeddings (`embedding_json`).
- **`findings`**: Audit findings linking a document to a control with compliance status (`PASS`, `PARTIAL`, `FAIL`, `INSUFFICIENT_EVIDENCE`).
- **`evidence`**: Grounded citations containing document excerpt, page number, section title, and semantic similarity score.
- **`risk_assessments`**: Inherent risk, likelihood ($1–5$), impact ($1–5$), control gap ($0–1.0$), and calculated score ($0–100$).
- **`remediation_tasks`**: Actionable 4-step engineering runbooks with priority, due date, assignee, and status (`OPEN`, `IN_PROGRESS`, `COMPLETED`, `VERIFIED`).
- **`reviews`**: Immutable human attestation actions (`APPROVE`, `REJECT`, `MODIFY`, `MARK_REVIEWED`) with mandatory justification comments.
- **`audit_logs`**: Chronological system audit trail recording all user, analysis, and workflow actions.
- **`reports`**: Compiled PDF reports with metadata, overall compliance score, and physical storage location.

---

## 3. Dense Vector Embedding & Semantic RAG Pipeline

```
Raw Text Chunk
     │
     ▼
Tokenization & Bigram Generation
     │
     ▼
Domain Vocabulary Cluster Projection (8 Regulatory Clusters x 48 Dims = 384 Dims)
  ├─ Cluster 0: Identity & Access Management (MFA, RBAC, SSO, FIDO2, PAM)
  ├─ Cluster 1: Cryptography & Protection (AES-256, TLS 1.3, KMS, Hashing)
  ├─ Cluster 2: Incident Management & CERT-In (72h, CSIRT, Forensics, Triage)
  ├─ Cluster 3: Governance & Regulatory Oversight (Board, Legal, Charter)
  ├─ Cluster 4: Third-Party & Supply Chain (SOC 2 Type II, Vendor Risk, Subprocessor)
  ├─ Cluster 5: Privacy, Consent & DPDP Rights (Notice, Withdrawal, DPO, Minor)
  ├─ Cluster 6: Asset Discovery & Telemetry (CMDB, SIEM, Splunk, Qualys, CVE)
  └─ Cluster 7: Resilience & Business Continuity (Air-Gapped, WORM, RTO/RPO)
     │
     ▼
L2-Unit Normalization (||v||₂ = 1.0)
     │
     ▼
Vector Dot-Product Cosine Similarity Matrix (In-Memory NumPy / pgvector <=>)
```

### Evidence Matching Thresholds:
- **Strong Evidence ($s \ge 0.50$)**: High semantic relevance. Grounded page citation mapped to finding.
- **Partial Evidence ($0.30 \le s < 0.50$)**: Moderate semantic alignment. Used to support `PARTIAL` compliance findings.
- **Insufficient Evidence ($s < 0.30$)**: Insufficient grounded context. The control is marked as `INSUFFICIENT_EVIDENCE` to prevent hallucination.

---

## 4. Deterministic Risk Engine Formula

The risk engine computes residual risk scores through a standardized mathematical formula:

$$\text{Raw Risk} = \left( w_L \times \text{Likelihood} + w_I \times \text{Impact} + w_G \times (\text{ControlGap} \times 5) \right) \times 20$$

Where:
- $\text{Likelihood} \in [1, 5]$
- $\text{Impact} \in [1, 5]$
- $\text{ControlGap} \in [0.0, 1.0]$:
  - $\text{PASS} = 0.10$
  - $\text{PARTIAL} = 0.50$
  - $\text{FAIL} = 0.90$
  - $\text{INSUFFICIENT\_EVIDENCE} = 0.65$
- Standard enterprise factor weights:
  - $w_L = 0.35$
  - $w_I = 0.40$
  - $w_G = 0.25$
  - $(w_L + w_I + w_G = 1.0)$

### Severity Classifications:
| Calculated Score | Severity Classification | SLA Remediation Window |
|---|---|---|
| **0 – 24** | `LOW` | 90 Days |
| **25 – 49** | `MEDIUM` | 30 Days |
| **50 – 74** | `HIGH` | 21 Days |
| **75 – 100** | `CRITICAL` | 14 Days |

---

## 5. Human-in-the-Loop Review State Machine

```
              ┌───────────────────────────┐
              │     PENDING REVIEW        │
              └─────────────┬─────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
        ▼                   ▼                   ▼
┌───────────────┐   ┌───────────────┐   ┌───────────────┐
│   APPROVED    │   │   MODIFIED    │   │   REJECTED    │
│ (Attested)    │   │ (Overridden)  │   │ (Discarded)   │
└───────────────┘   └───────────────┘   └───────────────┘
                            │
                            ▼
                    ┌───────────────┐
                    │ MARK_REVIEWED │
                    │ (Formal Att.) │
                    └───────────────┘
```

- **Mandatory Justification**: Rejection or modification of findings mandates written reviewer rationale.
- **Auditor Overrides**: Reviewers can override status (`PASS`, `PARTIAL`, `FAIL`), severity, and risk scores. Overrides are recorded in the review entity and captured in the immutable audit trail.
- **RBAC Authorization**: Only authorized roles (`admin`, `auditor`, `compliance_officer`) can submit review decisions. Unauthorized roles (`viewer`) are rejected with `403 Forbidden`.

---

## 6. Two-Pass PDF Report Generation Engine

VeriDexa utilizes ReportLab Platypus and a custom `NumberedCanvas` class:

1. **First Pass (`showPage`)**: Platypus builds all document elements (cover page, scorecards, framework breakdown, evidence-to-control matrix, prescriptive remediation runbooks, sign-off blocks) while accumulating canvas page states.
2. **Second Pass (`save`)**: The total page count is calculated dynamically. Running headers (document name, confidentiality markings) and running footers (`Page X of Y`, timestamp, audit hash) are drawn onto every page before emitting the final binary stream.

---

## 7. Security & Defenses

- **Strict Input Sanitization**: File names are stripped of path traversal patterns (`../../etc/passwd` &rarr; `passwd`).
- **File Extension Whitelisting**: Strictly restricts uploads to `.pdf`, `.docx`, and `.txt`. Dangerous executable extensions (`.exe`, `.sh`, `.bat`, `.py`) are rejected with `400 Bad Request`.
- **SQL Injection Immunity**: All database interactions use SQLAlchemy 2.0 parameterized queries. Query parameters containing SQL injection payloads (`' OR '1'='1`) are handled as literal search values without executing.
- **Enterprise HTTP Security Headers**: Every response includes `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `X-XSS-Protection: 1; mode=block`.
