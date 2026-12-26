# VeriDexa

> **AI-Powered Compliance & Risk Review Harness**  
> *Evidence-Grounded • Deterministic Risk Scoring • Human-in-the-Loop Attestation*

**Live Deployment:** https://veridexa-tawny.vercel.app

---

## 1. Overview

**VeriDexa** is an evidence-grounded Governance, Risk, and Compliance (GRC) platform that evaluates enterprise security and privacy policy documents against regulatory frameworks using an end-to-end traceable pipeline:

$$\text{Document} \longrightarrow \text{Evidence} \longrightarrow \text{Control} \longrightarrow \text{Finding} \longrightarrow \text{Risk} \longrightarrow \text{Remediation} \longrightarrow \text{Human Review} \longrightarrow \text{PDF Report}$$

### Core Capabilities
- **Zero-Hallucination Evidence Grounding:** Every compliance finding is anchored to verbatim excerpts from uploaded `.pdf`, `.docx`, or `.txt` documents with page numbers, section titles, and retrieval confidence scores. Claims without verifiable evidence are automatically classified as `INSUFFICIENT_EVIDENCE`.
- **Hybrid AI + Deterministic Architecture:** Uses Google Gemini (`gemini-3.5-flash-lite` + `gemini-embedding-001`) or OpenAI (`gpt-4o-mini` + `text-embedding-3-small`) when configured, with automatic fallback to a deterministic local compliance & embedding engine.
- **Real-Time Streaming Analysis (SSE):** Live Server-Sent Events stream (`/api/analysis/stream`) reports control-by-control progress in real time.
- **Deterministic Risk Engine:** Independently computes `0–100` risk scores and severity tiers (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) from Likelihood, Impact, Control Gap, and Evidence Confidence—with an interactive Risk Simulator in the UI.
- **Prescriptive 4-Step Remediation Runbooks:** Generates actionable engineering remediation plans with priority-based SLA due dates and lifecycle tracking (`OPEN` → `IN_PROGRESS` → `COMPLETED` → `VERIFIED`).
- **Human-in-the-Loop Attestation & Immutable Audit Trail:** Supports `APPROVE`, `REJECT`, `MODIFY` (with status/severity/risk overrides), and `MARK_REVIEWED` decisions with mandatory reviewer justification on rejections/modifications and an immutable audit log.
- **Audit-Grade PDF Reports:** Compiles executive multi-page compliance reports via ReportLab Platypus with findings matrices, citations, and attestation summaries.
- **Obsidian & Mint-Lime Glass UI:** Direct open-workspace Next.js 16 interface with frosted glass surfaces, continuous ambient animations, and a fixed navigation shell.

---

## 2. Architecture

```mermaid
flowchart TD
    A["Policy Upload (PDF / DOCX / TXT)"] --> B["PyMuPDF / python-docx Parser + SHA-256"]
    B --> C["Hierarchical Chunks + 384-d Vector Embeddings"]
    C --> D["Semantic RAG Retrieval & Control Matching"]
    D --> E["AI Compliance Analyzer (Gemini / OpenAI / Local Fallback)"]
    E --> F{"Anti-Hallucination Verbatim Check"}
    F --> G["Deterministic Risk Engine (0-100)"]
    G --> H["4-Step Remediation Runbooks"]
    G --> I["Human Review & Attestation Queue"]
    I --> J["Immutable Audit Trail"]
    H --> K["GRC Dashboard & Executive PDF Report"]
    I --> K
```

---

## 3. Supported Regulatory Frameworks

VeriDexa ships with pre-seeded authoritative controls (and supports adding custom frameworks and controls via the UI or API):

### NIST Cybersecurity Framework 2.0 (`NIST_CSF_2_0` — 10 Core Controls)
- **GOVERN (`GV`):** `GV.OC-01` (Organizational Context & Legal Obligations), `GV.SC-04` (Supply Chain Risk Management)
- **IDENTIFY (`ID`):** `ID.AM-01` (Asset Inventory & Cloud Discovery), `ID.RA-01` (Vulnerability Assessment & CVE SLAs)
- **PROTECT (`PR`):** `PR.AA-01` (Identity Management & FIDO2/MFA), `PR.DS-01` (Data Protection at Rest & in Transit)
- **DETECT (`DE`):** `DE.CM-01` (Continuous Telemetry & SIEM Monitoring)
- **RESPOND (`RS`):** `RS.MA-01` (Incident Management SOP), `RS.CO-02` (Regulatory Breach Reporting)
- **RECOVER (`RC`):** `RC.RP-01` (Air-Gapped Immutable Backups & DR Drills)

### India Digital Personal Data Protection Act, 2023 (`DPDP_ACT_2023` — 9 Statutory Controls)
- `DPDP-SEC-5` (Itemized Consent Notice), `DPDP-SEC-6` (Lawful Consent & Withdrawal Parity), `DPDP-SEC-8.5` (Technical Safeguards / Masking), `DPDP-SEC-8.6` (Breach Notification), `DPDP-SEC-8.7` (Data Erasure Schedules), `DPDP-SEC-9` (Children's Data & Age Verification), `DPDP-SEC-10` (Significant Data Fiduciary / DPO & DPIA), `DPDP-SEC-12` (Correction & Erasure Rights), `DPDP-SEC-13` (Grievance Redressal SLA).

---

## 4. Tech Stack

| Layer | Technologies |
|---|---|
| **Frontend** | Next.js 16.3 (App Router), React 19, TypeScript, Tailwind CSS 4, Lucide Icons |
| **Backend API** | FastAPI, Python 3.12+, Uvicorn, Pydantic v2 (`pydantic-settings`), `httpx` |
| **Database** | SQLAlchemy 2.0 — **SQLite** (local) / **Neon PostgreSQL** (Vercel production) |
| **File Storage** | Local filesystem (dev) / **Vercel Blob** private storage (`BLOB_READ_WRITE_TOKEN`) |
| **AI & RAG** | Google Gemini API / OpenAI API / Deterministic fallback, NumPy 384-d cosine retrieval |
| **Documents & PDF** | PyMuPDF (`fitz`), `python-docx`, ReportLab (`NumberedCanvas`) |
| **Deployment** | Vercel Services (`vercel.json`) + Docker / Docker Compose |

---

## 5. Project Structure

```text
VeriDexa/
├── vercel.json                  # Vercel Services config (frontend + FastAPI backend)
├── docker-compose.yml           # Multi-container local/VPS deployment
├── ARCHITECTURE.md              # System architecture specification
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, CORS, security headers, startup DB seeding
│   │   ├── api/
│   │   │   ├── dashboard.py     # /api/dashboard/overview analytics aggregation
│   │   │   └── modules.py       # Documents, frameworks, controls, RAG, analysis, risk, review, reports
│   │   ├── core/
│   │   │   ├── config.py        # Settings, DATABASE_URL normalization, AI & Blob config
│   │   │   └── database.py      # SQLAlchemy engine & session factory
│   │   ├── models/              # ORM models (Document, Framework, Control, Finding, Review, Report, AuditLog)
│   │   ├── schemas/             # Pydantic response contracts
│   │   └── services/            # parser, rag_engine, ai_provider, compliance_analyzer, risk_engine,
│   │                            # remediation_engine, review_engine, report_generator, blob_storage
│   ├── tests/                   # Automated unittest suite
│   ├── seed_frameworks.py       # Seeds NIST CSF 2.0 & DPDP Act 2023 controls
│   ├── seed_demo_data.py        # Optional enterprise demo dataset seeder
│   ├── requirements.txt         # Python dependencies
│   └── Dockerfile
└── frontend/
    ├── src/
    │   ├── app/                 # Next.js App Router pages (/dashboard, /documents, /analysis,
    │   │                        # /findings, /frameworks, /controls, /remediation,
    │   │                        # /review-queue, /audit-trail, /reports)
    │   ├── components/          # Layout shell (AppShell, Sidebar, TopNav) & dashboard widgets
    │   ├── lib/                 # API client (api.ts) & UI badge utilities (utils.ts)
    │   └── types/               # TypeScript domain interfaces
    ├── package.json
    └── Dockerfile
```

---

## 6. Local Quick Start

### Prerequisites
- **Python 3.12+**
- **Node.js 20+** and `npm`

### 1. Start the Backend (`http://127.0.0.1:8000`)
```powershell
cd backend
python -m venv ..\.venv
..\.venv\Scripts\Activate.ps1        # macOS/Linux: source ../.venv/bin/activate
pip install -r requirements.txt
copy .env.example .env                # Optional: add GEMINI_API_KEY or OPENAI_API_KEY
python seed_frameworks.py             # Auto-runs on startup if DB is empty
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
Swagger API docs are available at `http://127.0.0.1:8000/docs`.

### 2. Start the Frontend (`http://localhost:3000`)
```powershell
cd frontend
npm install
copy .env.example .env.local          # Sets NEXT_PUBLIC_API_URL="http://localhost:8000/api"
npm run dev
```
Open `http://localhost:3000` in your browser (automatically routes to `/dashboard`).

---

## 7. Deployment

### Option A: 100% on Vercel (Configured via `vercel.json`)
The repository is configured for **Vercel Services** (`vercel.json`):
- **Frontend:** Next.js 16 (`root: "frontend"`)
- **Backend:** FastAPI (`root: "backend"`, `entrypoint: "app.main:app"`)
- **Database:** Neon Postgres (`DATABASE_URL` / `POSTGRES_URL`)
- **Storage:** Private Vercel Blob (`BLOB_READ_WRITE_TOKEN`)
- **Environment Variables:** `GEMINI_API_KEY` (or `OPENAI_API_KEY`), `AI_PROVIDER=auto`, `NEXT_PUBLIC_API_URL=/api`, `VERCEL_SUPPORT_LARGE_FUNCTIONS=1`

```bash
vercel deploy --prod --yes
```

### Option B: Docker Compose
```bash
docker compose up -d --build
```
Serves the frontend on port `3000` and the backend on port `8000` with a persistent `veridexa_storage` volume.

---

## 8. REST API Reference

- **System:** `GET /health`
- **Dashboard:** `GET /api/dashboard/overview`
- **Documents:** `GET /api/documents`, `POST /api/documents/upload`, `GET /api/documents/{id}`, `DELETE /api/documents/{id}`
- **Frameworks & Controls:** `GET /api/frameworks`, `POST /api/frameworks`, `GET /api/controls`, `POST /api/controls`, `POST /api/controls/{id}/requirements`
- **RAG & Compliance Analysis:** `POST /api/rag/search`, `POST /api/rag/match-controls`, `POST /api/analysis/run`, `POST /api/analysis/stream`, `GET /api/analysis/results/{document_id}`
- **AI Config:** `GET /api/ai/config`, `POST /api/ai/config`
- **Risk Engine:** `POST /api/risk/calculate`, `POST /api/risk/assess/{finding_id}`, `GET /api/risk/config`, `POST /api/risk/config`
- **Findings & Review Queue:** `GET /api/findings`, `GET /api/findings/{id}`, `GET /api/review-queue`, `POST /api/review-queue/{finding_id}`, `GET /api/findings/{id}/reviews`
- **Remediation:** `GET /api/remediation`, `POST /api/remediation`, `POST /api/remediation/generate/{finding_id}`, `POST /api/remediation/generate-all/{document_id}`, `PUT /api/remediation/{id}`, `DELETE /api/remediation/{id}`
- **Audit Trail & Reports:** `GET /api/audit-trail`, `POST /api/reports/generate`, `GET /api/reports`, `GET /api/reports/{id}/download`, `DELETE /api/reports/{id}`

---

## 9. Running Tests

```powershell
cd backend
..\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v
```

---

[Copyright © 2026 Kartik Jansari. All rights reserved.](COPYRIGHT.md)
