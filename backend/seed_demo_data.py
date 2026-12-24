"""
VeriDexa Comprehensive Enterprise Demo Dataset Seeder.
Populates the complete, traceable compliance lifecycle:
Document -> Evidence -> Control -> Finding -> Risk -> Remediation -> Human Review -> Report.
"""

import os
import sys
import json
import uuid
from datetime import datetime, timezone, timedelta, date

# Ensure backend directory is in path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from app.core.database import SessionLocal, Base, engine
from app.models.user import AuditLog
from app.models.compliance import Framework, Control, Requirement
from app.models.document import Document, DocumentChunk
from app.models.finding import Finding, Evidence, RiskAssessment
from app.models.workflow import RemediationTask, Review, Report
from app.services.document_parser import sanitize_filename, compute_sha256
from app.services.rag_engine import ComplianceEmbeddingEngine
from app.services.report_generator import generate_compliance_pdf
from seed_frameworks import seed_frameworks

STORAGE_DOCS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "storage", "documents"))
os.makedirs(STORAGE_DOCS_DIR, exist_ok=True)

STORAGE_REPORTS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "storage", "reports"))
os.makedirs(STORAGE_REPORTS_DIR, exist_ok=True)


DEMO_DOCUMENTS = [
    {
        "filename": "Acme_Cloud_Security_Architecture_2026.txt",
        "description": "Acme Financial Enterprise Cloud Security Architecture, Access Control & Monitoring Specification 2026.",
        "pages": [
            {
                "page_number": 1,
                "sections": [
                    (
                        "1.0 Executive Overview & Cloud Scope",
                        "Acme Financial operates a multi-region cloud banking infrastructure on AWS and Microsoft Azure. All production services adhere to strict compliance mandates including the NIST Cybersecurity Framework 2.0 and regional data sovereignty regulations. This architecture specification governs authentication, encryption, telemetry, and supply chain controls."
                    ),
                    (
                        "2.0 Identity Management & Multi-Factor Authentication",
                        "In compliance with NIST CSF PR.AA-01, all internal, developer, and administrative access to cloud management consoles, Kubernetes clusters, and production databases strictly mandates hardware-backed FIDO2/WebAuthn Multi-Factor Authentication (MFA) or Okta Verify with biometrics. Single Sign-On (SSO) is enforced through centralized Identity Providers with automated just-in-time privilege escalation and 8-hour session timeouts."
                    ),
                    (
                        "3.0 Cryptographic Safeguards & Key Management",
                        "In compliance with NIST CSF PR.DS-01, data protection at rest is enforced using AES-256-GCM across all AWS S3 storage buckets, Amazon RDS PostgreSQL instances, and Azure Blob containers. Encryption keys are managed via AWS Key Management Service (KMS) with automated annual key rotation and dual-custody access policies. All data in transit is protected using TLS 1.3 (with fallback to TLS 1.2 minimum) with strict cipher suite whitelisting and HSTS enforced."
                    ),
                ]
            },
            {
                "page_number": 2,
                "sections": [
                    (
                        "4.0 Continuous Telemetry & SIEM Monitoring",
                        "In alignment with NIST CSF DE.CM-01, AWS CloudTrail, VPC Flow Logs, and Azure Activity Logs are aggregated into a centralized enterprise Splunk SIEM cluster. High-severity alerts trigger automated PagerDuty incidents within 60 seconds. However, automated cross-cloud correlation between AWS guardduty and Azure Defender telemetry remains partially implemented and currently requires manual correlation by SOC Tier-2 analysts during multi-cloud threat investigations."
                    ),
                    (
                        "5.0 Supply Chain & Third-Party Vendor Risk",
                        "Under NIST CSF GV.SC-04, all critical technology suppliers must undergo rigorous security reviews. While initial vendor questionnaires are completed prior to procurement, mandatory annual SOC 2 Type II audit collections and continuous external posture assessments are currently missing for 3 core SaaS marketing and analytics sub-processors. Vendor risk scoring has not been updated within the past 14 months."
                    ),
                    (
                        "6.0 Security Incident Response & Regulatory Escalation",
                        "In alignment with NIST CSF RS.MA-01 and RS.CO-02, the Security Incident Response Plan (SIRP) defines formal escalation runbooks. Severity-1 incidents mandate containment initiation within 15 minutes and executive notification within 60 minutes. Statutory cyber incident reporting to national computer emergency response teams (CERT-In) is formally mandated within the statutory 72-hour window."
                    ),
                ]
            }
        ]
    },
    {
        "filename": "FinTech_Customer_Data_Privacy_Policy_DPDP_2023.txt",
        "description": "Customer Personal Data Protection, Consent Governance & Data Principal Rights Policy under India DPDP Act 2023.",
        "pages": [
            {
                "page_number": 1,
                "sections": [
                    (
                        "1.0 Data Fiduciary Governance & Resident DPO",
                        "Acme FinTech acts as a Significant Data Fiduciary under the Digital Personal Data Protection (DPDP) Act, 2023. In accordance with Section 10, the Board of Directors has formally appointed Ms. Ananya Sharma as the resident Data Protection Officer (DPO), based in Bengaluru, India. The DPO serves as the primary liaison to the Data Protection Board of India and oversees annual Data Protection Impact Assessments (DPIA)."
                    ),
                    (
                        "2.0 Itemized Consent Notice Prior to Processing",
                        "In accordance with DPDP Section 5, prior to collecting any personal data from customer data principals, a clear, standalone, itemized notice is presented in English and scheduled regional languages. The notice specifies the precise categories of personal data collected, specific processing purposes for credit underwriting, and instructions on exercising principal rights."
                    ),
                    (
                        "3.0 Lawful Consent & Withdrawal of Consent",
                        "Under DPDP Section 6, consent given by a Data Principal must be free, specific, informed, unconditional, and unambiguous. All consents are logged immutably with cryptographic timestamps. However, contrary to Section 6(4), the mobile banking app currently lacks an automated self-service digital consent withdrawal toggle, requiring users to manually email privacy@acmefintech.in, introducing a 7-day administrative resolution lag."
                    ),
                ]
            },
            {
                "page_number": 2,
                "sections": [
                    (
                        "4.0 Technical Safeguards & Data Minimization",
                        "In compliance with DPDP Section 8.5, technical and operational safeguards are implemented to protect personal data. Customer Aadhaar numbers and Permanent Account Numbers (PAN) are masked at the database presentation layer using dynamic cryptographic tokenization, restricting plaintext access strictly to authorized compliance officers."
                    ),
                    (
                        "5.0 Purpose Fulfillment & Data Erasure Schedules",
                        "In accordance with DPDP Section 8.7, customer personal data is retained only for the duration necessary to satisfy the stated credit assessment purpose. Automated purge routines permanently delete transaction logs 3 years after account closure, except where preservation is mandated by the Reserve Bank of India (RBI) master directions."
                    ),
                    (
                        "6.0 Processing of Minor / Children Personal Data",
                        "Under DPDP Section 9, processing personal data of children under 18 years requires verifiable parental consent and prohibits behavioral tracking or targeted advertising. While Acme FinTech terms restrict credit facilities to individuals 18 years and above, the digital onboarding flow currently lacks a documented age verification mechanism or parental consent verification protocol in the written policy."
                    ),
                ]
            }
        ]
    },
    {
        "filename": "Enterprise_Business_Continuity_and_Disaster_Recovery_Playbook.txt",
        "description": "Enterprise Asset Discovery, Air-Gapped Immutable Backups & Business Continuity Playbook.",
        "pages": [
            {
                "page_number": 1,
                "sections": [
                    (
                        "1.0 Asset Inventory & Cloud Infrastructure Discovery",
                        "In compliance with NIST CSF ID.AM-01, Acme Financial maintains a continuous automated asset discovery pipeline. AWS Config and Terraform state files synchronize hourly with our Configuration Management Database (CMDB), achieving 99.8% asset discovery coverage across production virtual machines, serverless lambdas, and container registries."
                    ),
                    (
                        "2.0 Air-Gapped Immutable Backups & Ransomware Resilience",
                        "In compliance with NIST CSF RC.RP-01, all production database snapshots and object store archives are replicated daily to an isolated, air-gapped AWS Backup Vault protected by AWS Backup Vault Lock in Compliance Mode (Write-Once-Read-Many / WORM). Backup retention is locked for 90 days and cannot be deleted by any credential, including root administrative accounts."
                    ),
                ]
            },
            {
                "page_number": 2,
                "sections": [
                    (
                        "3.0 Disaster Recovery Testing & RTO/RPO Metrics",
                        "In alignment with NIST CSF RC.RP-01, business continuity restoration drills are executed semi-annually. The enterprise Recovery Time Objective (RTO) is established at 2 hours for tier-1 core banking, and Recovery Point Objective (RPO) is set at 15 minutes. The most recent failover test conducted in Q1 2026 achieved full service cutover in 47 minutes with zero transaction data loss."
                    ),
                    (
                        "4.0 Vulnerability Management & Continuous Perimeter Scanning",
                        "In compliance with NIST CSF ID.RA-01, Qualys Cloud Agents perform continuous vulnerability assessment across all cloud compute instances. External network perimeters are scanned weekly. Critical vulnerabilities (CVSS >= 9.0) mandate remediation within 14 calendar days, enforced through automated Jira ticketing and engineering escalation."
                    ),
                ]
            }
        ]
    }
]


def seed_demo_data(verbose: bool = True):
    """Seed comprehensive end-to-end demo data across all modules."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    embedding_engine = ComplianceEmbeddingEngine()

    try:
        if verbose:
            print("\n[Step 1/8] Ensuring Regulatory Frameworks & Controls are seeded...")
        seed_frameworks()

        # Retrieve Frameworks
        nist_fw = db.query(Framework).filter(Framework.code == "NIST_CSF_2_0").first()
        dpdp_fw = db.query(Framework).filter(Framework.code == "DPDP_ACT_2023").first()

        # Step 2: Open-Workspace Mode (No user login accounts needed)
        if verbose:
            print("[Step 2/8] Configuring open compliance workspace (no login accounts required)...")

        # Step 3: Seed Documents & Chunks
        if verbose:
            print("[Step 3/8] Ingesting 3 realistic enterprise compliance documents and generating vector embeddings...")

        seeded_docs = {}
        for doc_def in DEMO_DOCUMENTS:
            clean_filename = sanitize_filename(doc_def["filename"])
            file_path = os.path.join(STORAGE_DOCS_DIR, clean_filename)

            # Build full text representation
            full_text_parts = []
            for page in doc_def["pages"]:
                full_text_parts.append(f"--- PAGE {page['page_number']} ---")
                for sec_title, sec_content in page["sections"]:
                    full_text_parts.append(f"\n## {sec_title}\n{sec_content}\n")
            full_text = "\n".join(full_text_parts)

            # Write file to disk
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(full_text)

            sha256 = compute_sha256(file_path)
            file_size = os.path.getsize(file_path)
            total_pages = len(doc_def["pages"])

            db_doc = db.query(Document).filter(Document.filename == clean_filename).first()
            if not db_doc:
                db_doc = Document(
                    user_id=None,
                    filename=clean_filename,
                    file_path=file_path,
                    file_type="txt",
                    file_size=file_size,
                    status="PROCESSED",
                    sha256_hash=sha256,
                    page_count=total_pages,
                    description=doc_def["description"],
                )
                db.add(db_doc)
                db.commit()
                db.refresh(db_doc)

                # Generate Chunks & Embeddings
                chunk_idx = 0
                for page in doc_def["pages"]:
                    p_num = page["page_number"]
                    for sec_title, sec_content in page["sections"]:
                        chunk_idx += 1
                        chunk_text = f"Section: {sec_title}\n{sec_content}"
                        vec = embedding_engine.embed_text(chunk_text)
                        approx_tokens = len(sec_content.split()) * 4 // 3

                        db_chunk = DocumentChunk(
                            document_id=db_doc.id,
                            chunk_index=chunk_idx,
                            page_number=p_num,
                            section_title=sec_title,
                            content=sec_content,
                            token_count=approx_tokens,
                            embedding_json=json.dumps(vec),
                        )
                        db.add(db_chunk)

                db.commit()
                db.refresh(db_doc)

            seeded_docs[clean_filename] = db_doc
            if verbose:
                print(f"  -> Ingested: {clean_filename} ({total_pages} pages, {len(db_doc.chunks)} chunks)")

        doc_cloud = seeded_docs["Acme_Cloud_Security_Architecture_2026.txt"]
        doc_privacy = seeded_docs["FinTech_Customer_Data_Privacy_Policy_DPDP_2023.txt"]
        doc_dr = seeded_docs["Enterprise_Business_Continuity_and_Disaster_Recovery_Playbook.txt"]

        # Step 4: Seed Findings, Grounded Evidence & Risk Assessments
        if verbose:
            print("[Step 4/8] Seeding grounded findings, risk evaluations, and evidence links...")

        def get_ctrl(cid: str) -> Control:
            ctrl = db.query(Control).filter(Control.control_id == cid).first()
            if not ctrl:
                raise ValueError(f"Control {cid} not found!")
            return ctrl

        findings_data = [
            # Document 1 (Cloud Security) -> NIST CSF 2.0
            {
                "document": doc_cloud,
                "control": get_ctrl("PR.AA-01"),
                "status": "PASS",
                "severity": "LOW",
                "risk_score": 12,
                "title": "Hardware-backed FIDO2 MFA and SSO enforced across all cloud management consoles.",
                "explanation": "The policy establishes strict identity access controls requiring hardware-backed FIDO2 MFA and WebAuthn for all cloud management consoles, Kubernetes clusters, and databases. Session timeouts are set to 8 hours with automated JIT privilege escalation.",
                "missing_requirements": "",
                "recommendation": "Maintain current MFA enforcement and conduct quarterly audits of dormant administrative credentials.",
                "evidence_chunk_idx": 2,
                "evidence_quote": "all internal, developer, and administrative access to cloud management consoles, Kubernetes clusters, and production databases strictly mandates hardware-backed FIDO2/WebAuthn Multi-Factor Authentication (MFA)...",
                "confidence": 0.94,
                "risk_l": 1, "risk_i": 3, "risk_gap": 0.15,
                "review_action": "APPROVE",
                "reviewed": True,
                "reviewer_comments": "Verified technical implementation with AWS IAM identity center export. Compliant with NIST CSF 2.0 PR.AA-01.",
            },
            {
                "document": doc_cloud,
                "control": get_ctrl("PR.DS-01"),
                "status": "PASS",
                "severity": "LOW",
                "risk_score": 15,
                "title": "AES-256-GCM encryption at rest across all storage/databases and TLS 1.3 in transit.",
                "explanation": "Cryptographic safeguards satisfy PR.DS-01. Data at rest is encrypted with AES-256-GCM across AWS S3, RDS, and Azure Blob storage using KMS with automated annual rotation. Data in transit is enforced via TLS 1.3 with strict cipher suites.",
                "missing_requirements": "",
                "recommendation": "Continue automated KMS key rotation and monitor for deprecated cipher suites.",
                "evidence_chunk_idx": 3,
                "evidence_quote": "data protection at rest is enforced using AES-256-GCM across all AWS S3 storage buckets, Amazon RDS PostgreSQL instances, and Azure Blob containers. Encryption keys are managed via AWS Key Management Service (KMS)...",
                "confidence": 0.92,
                "risk_l": 1, "risk_i": 4, "risk_gap": 0.18,
                "review_action": "APPROVE",
                "reviewed": True,
                "reviewer_comments": "Verified AWS KMS key policies and TLS cipher whitelisting in Terraform configs. Full pass.",
            },
            {
                "document": doc_cloud,
                "control": get_ctrl("DE.CM-01"),
                "status": "PARTIAL",
                "severity": "MEDIUM",
                "risk_score": 45,
                "title": "Centralized Splunk SIEM operational, but automated cross-cloud correlation remains manual.",
                "explanation": "Telemetry ingestion is implemented for AWS CloudTrail, VPC Flow, and Azure Activity logs into Splunk with 60s alerting. However, automated correlation between AWS GuardDuty and Azure Defender is missing, relying on manual SOC analyst correlation.",
                "missing_requirements": "Automated cross-cloud correlation between AWS GuardDuty and Azure Defender telemetry.",
                "recommendation": "Deploy bi-directional webhook linking GuardDuty findings to Azure Defender for automated multi-cloud correlation.",
                "evidence_chunk_idx": 4,
                "evidence_quote": "automated cross-cloud correlation between AWS guardduty and Azure Defender telemetry remains partially implemented and currently requires manual correlation by SOC Tier-2 analysts during multi-cloud threat investigations.",
                "confidence": 0.85,
                "risk_l": 3, "risk_i": 3, "risk_gap": 0.50,
                "review_action": "MODIFY",
                "reviewed": True,
                "reviewer_comments": "Downgraded finding to PARTIAL. Compensating control exists via 24/7 Tier-2 SOC staffing, but cross-cloud correlation automation is required before year-end.",
                "remediation": {
                    "title": "Automate Cross-Cloud SIEM Telemetry Correlation (AWS & Azure)",
                    "priority": "MEDIUM",
                    "assigned_to": "devsecops-lead@veridexa.com",
                    "days_due": 30,
                    "status": "IN_PROGRESS",
                    "problem_statement": "Cross-cloud threat telemetry between AWS GuardDuty and Azure Defender currently requires manual analyst triage, creating an alert response bottleneck.",
                    "recommended_action": "Deploy automated webhook ingestion pipeline to correlate multi-cloud security telemetry within Splunk Enterprise Security.",
                    "expected_outcome": "Unified cross-cloud security alerts with under 3-minute end-to-end correlation latency.",
                    "steps": [
                        "Deploy Splunk CIM (Common Information Model) mapping for Azure Activity and AWS CloudTrail.",
                        "Configure bi-directional API webhook linking AWS GuardDuty findings to Azure Defender security alerts.",
                        "Draft automated correlation rule for privilege escalation detection spanning both cloud providers.",
                        "Conduct tabletop simulation validating cross-cloud alert firing within 3 minutes.",
                    ]
                }
            },
            {
                "document": doc_cloud,
                "control": get_ctrl("GV.SC-04"),
                "status": "FAIL",
                "severity": "CRITICAL",
                "risk_score": 88,
                "title": "Mandatory annual SOC 2 Type II audit collections missing for 3 critical SaaS sub-processors.",
                "explanation": "Under NIST CSF GV.SC-04, supply chain risk management mandates independent third-party audits for critical cloud suppliers. The policy acknowledges that 3 core SaaS marketing and analytics vendors lack active SOC 2 Type II reports, and vendor risk scores have lapsed for 14 months.",
                "missing_requirements": "Mandatory annual SOC 2 Type II audit collections and continuous external posture assessments for all Tier-1 suppliers.",
                "recommendation": "Issue formal compliance demand letters to the 3 non-compliant vendors and institute contractual right-to-terminate clauses.",
                "evidence_chunk_idx": 5,
                "evidence_quote": "mandatory annual SOC 2 Type II audit collections and continuous external posture assessments are currently missing for 3 core SaaS marketing and analytics sub-processors. Vendor risk scoring has not been updated within the past 14 months.",
                "confidence": 0.91,
                "risk_l": 4, "risk_i": 5, "risk_gap": 0.90,
                "review_action": "PENDING",
                "reviewed": False,
                "reviewer_comments": None,
                "remediation": {
                    "title": "Remediate Critical Supply Chain Audit Deficiencies & Collect SOC 2 Reports",
                    "priority": "CRITICAL",
                    "assigned_to": "vendor-risk-lead@veridexa.com",
                    "days_due": 14,
                    "status": "OPEN",
                    "problem_statement": "3 critical SaaS sub-processors process customer data without active SOC 2 Type II certifications, posing regulatory liability under supply chain frameworks.",
                    "recommended_action": "Collect updated SOC 2 Type II reports or initiate offboarding of non-compliant suppliers.",
                    "expected_outcome": "100% of Tier-1 third-party suppliers possess validated annual SOC 2 Type II or ISO 27001 certifications.",
                    "steps": [
                        "Issue formal audit demand notices to the 3 non-compliant SaaS vendors requesting updated SOC 2 Type II or ISO 27001 certifications.",
                        "Establish vendor risk scorecard in centralized TPRM platform with automated 365-day expiration alerts.",
                        "Institute contractual right-to-terminate clauses for suppliers failing to submit annual audit certifications within 30 days.",
                        "Present vendor compliance exception dossier to the CISO for formal risk acceptance or supplier offboarding.",
                    ]
                }
            },

            # Document 2 (Privacy Policy) -> DPDP Act 2023
            {
                "document": doc_privacy,
                "control": get_ctrl("DPDP-SEC-5"),
                "status": "PASS",
                "severity": "LOW",
                "risk_score": 14,
                "title": "Bilingual standalone itemized consent notice presented prior to personal data collection.",
                "explanation": "The policy complies fully with DPDP Section 5 by presenting an itemized, standalone consent notice in English and scheduled regional languages prior to collecting personal data for underwriting, including details on rights exercise.",
                "missing_requirements": "",
                "recommendation": "Maintain multi-lingual consent notices and conduct annual reviews of purpose descriptions.",
                "evidence_chunk_idx": 2,
                "evidence_quote": "prior to collecting any personal data from customer data principals, a clear, standalone, itemized notice is presented in English and scheduled regional languages. The notice specifies the precise categories of personal data collected...",
                "confidence": 0.95,
                "risk_l": 1, "risk_i": 3, "risk_gap": 0.15,
                "review_action": "APPROVE",
                "reviewed": True,
                "reviewer_comments": "Verified mobile UI flow. Itemized notices comply with DPDP Section 5 statutory mandates.",
            },
            {
                "document": doc_privacy,
                "control": get_ctrl("DPDP-SEC-6"),
                "status": "FAIL",
                "severity": "HIGH",
                "risk_score": 78,
                "title": "Mobile app lacks automated self-service consent withdrawal toggle, violating DPDP Section 6(4).",
                "explanation": "DPDP Section 6(4) requires that Data Principals be provided with the ease of withdrawing consent through comparable digital mechanisms. The policy reveals that consent withdrawal currently requires a manual email request with a 7-day administrative lag.",
                "missing_requirements": "Automated digital consent withdrawal toggle comparable to consent provision mechanism.",
                "recommendation": "Implement self-service consent revocation controls inside the customer mobile app with real-time processing cessation.",
                "evidence_chunk_idx": 3,
                "evidence_quote": "contrary to Section 6(4), the mobile banking app currently lacks an automated self-service digital consent withdrawal toggle, requiring users to manually email privacy@acmefintech.in, introducing a 7-day administrative resolution lag.",
                "confidence": 0.93,
                "risk_l": 4, "risk_i": 4, "risk_gap": 0.85,
                "review_action": "APPROVE",
                "reviewed": True,
                "reviewer_comments": "Non-compliance confirmed with legal counsel. High regulatory penalty risk under DPDP Act Schedule. Immediate engineering remediation required.",
                "remediation": {
                    "title": "Deploy In-App Self-Service Consent Revocation Mechanism",
                    "priority": "HIGH",
                    "assigned_to": "mobile-engineering-lead@veridexa.com",
                    "days_due": 21,
                    "status": "IN_PROGRESS",
                    "problem_statement": "Manual email withdrawal violates DPDP Sec 6(4) mandate for digital parity in consent revocation ease.",
                    "recommended_action": "Build and release in-app self-service consent management toggle for iOS and Android platforms.",
                    "expected_outcome": "Immediate automated cessation of data processing upon digital consent withdrawal by Data Principals.",
                    "steps": [
                        "Build 'Manage Data & Consents' privacy dashboard in the iOS and Android mobile settings menu.",
                        "Implement instantaneous API hook to propagate consent revocation events to marketing and analytics pipelines.",
                        "Ensure revocation triggers automated data processing cessation within 60 seconds of user confirmation.",
                        "Deploy automated confirmation SMS/email receipt to the Data Principal validating consent withdrawal.",
                    ]
                }
            },
            {
                "document": doc_privacy,
                "control": get_ctrl("DPDP-SEC-8.5"),
                "status": "PASS",
                "severity": "LOW",
                "risk_score": 16,
                "title": "Dynamic cryptographic masking on Aadhaar and PAN numbers at presentation layer.",
                "explanation": "Statutory safeguards comply with DPDP Section 8.5. Customer Aadhaar and PAN numbers are tokenized and dynamically masked, restricting plaintext visibility strictly to authorized compliance officers.",
                "missing_requirements": "",
                "recommendation": "Conduct semi-annual access audits of users granted plaintext unmasking privileges.",
                "evidence_chunk_idx": 4,
                "evidence_quote": "Customer Aadhaar numbers and Permanent Account Numbers (PAN) are masked at the database presentation layer using dynamic cryptographic tokenization, restricting plaintext access strictly to authorized compliance officers.",
                "confidence": 0.90,
                "risk_l": 1, "risk_i": 4, "risk_gap": 0.20,
                "review_action": "APPROVE",
                "reviewed": True,
                "reviewer_comments": "Inspected dynamic data masking on PostgreSQL views. Verified compliant with UIDAI and DPDP requirements.",
            },
            {
                "document": doc_privacy,
                "control": get_ctrl("DPDP-SEC-9"),
                "status": "INSUFFICIENT_EVIDENCE",
                "severity": "MEDIUM",
                "risk_score": 52,
                "title": "Policy terms restrict users to 18+, but verifiable age-gating and parental consent workflows are undocumented.",
                "explanation": "DPDP Section 9 prohibits processing personal data of children without verifiable parental consent. While the policy states a minimum age of 18, it fails to document technical age-verification mechanisms or parental consent workflows.",
                "missing_requirements": "Documented technical verification of age and verifiable parental consent workflow for any minor data processing.",
                "recommendation": "Implement mandatory e-KYC age verification check during digital onboarding and document policy safeguards.",
                "evidence_chunk_idx": 6,
                "evidence_quote": "While Acme FinTech terms restrict credit facilities to individuals 18 years and above, the digital onboarding flow currently lacks a documented age verification mechanism or parental consent verification protocol in the written policy.",
                "confidence": 0.72,
                "risk_l": 3, "risk_i": 4, "risk_gap": 0.65,
                "review_action": "PENDING",
                "reviewed": False,
                "reviewer_comments": None,
                "remediation": {
                    "title": "Establish Documented Age-Gating and Minor Safeguards Workflow",
                    "priority": "MEDIUM",
                    "assigned_to": "compliance-product@veridexa.com",
                    "days_due": 30,
                    "status": "OPEN",
                    "problem_statement": "Digital onboarding lacks formal age verification documentation, creating statutory exposure under DPDP Section 9.",
                    "recommended_action": "Integrate DigiLocker/e-KYC age verification check and formalize minor processing prohibition in policy annexure.",
                    "expected_outcome": "100% of onboarded users undergo automated date-of-birth verification before account activation.",
                    "steps": [
                        "Integrate mandatory DigiLocker or Aadhaar e-KYC age verification check into digital customer onboarding.",
                        "Formally amend the Customer Privacy Policy to document verifiable parental consent protocols.",
                        "Implement automated blocking of algorithmic behavioral profiling for any flagged minor accounts.",
                        "Submit updated policy annexure to Chief Compliance Officer for formal approval.",
                    ]
                }
            },
            {
                "document": doc_privacy,
                "control": get_ctrl("DPDP-SEC-10"),
                "status": "PASS",
                "severity": "LOW",
                "risk_score": 10,
                "title": "Resident Data Protection Officer appointed in Bengaluru and registered with Board.",
                "explanation": "The enterprise satisfies DPDP Section 10 obligations for Significant Data Fiduciaries by appointing a resident DPO (Ms. Ananya Sharma) in Bengaluru and conducting mandatory periodic DPIAs.",
                "missing_requirements": "",
                "recommendation": "Ensure DPO contact details remain prominently displayed across all consumer-facing privacy notices.",
                "evidence_chunk_idx": 1,
                "evidence_quote": "In accordance with Section 10, the Board of Directors has formally appointed Ms. Ananya Sharma as the resident Data Protection Officer (DPO), based in Bengaluru, India. The DPO serves as the primary liaison to the Data Protection Board of India...",
                "confidence": 0.96,
                "risk_l": 1, "risk_i": 2, "risk_gap": 0.10,
                "review_action": "APPROVE",
                "reviewed": True,
                "reviewer_comments": "Appointment letter and Board resolution verified. Fully compliant.",
            },

            # Document 3 (BCP & DR) -> NIST CSF 2.0
            {
                "document": doc_dr,
                "control": get_ctrl("ID.AM-01"),
                "status": "PASS",
                "severity": "LOW",
                "risk_score": 15,
                "title": "Hourly automated AWS Config and Terraform CMDB synchronization achieving 99.8% asset coverage.",
                "explanation": "Asset inventory meets NIST CSF ID.AM-01 requirements through continuous automated discovery linking AWS Config and Terraform state files with the central CMDB.",
                "missing_requirements": "",
                "recommendation": "Expand automated discovery scanning to ephemeral container workloads in Kubernetes.",
                "evidence_chunk_idx": 1,
                "evidence_quote": "AWS Config and Terraform state files synchronize hourly with our Configuration Management Database (CMDB), achieving 99.8% asset discovery coverage across production virtual machines, serverless lambdas, and container registries.",
                "confidence": 0.92,
                "risk_l": 1, "risk_i": 3, "risk_gap": 0.18,
                "review_action": "APPROVE",
                "reviewed": True,
                "reviewer_comments": "CMDB coverage verified against AWS Organization accounts. Compliant.",
            },
            {
                "document": doc_dr,
                "control": get_ctrl("RC.RP-01"),
                "status": "PASS",
                "severity": "LOW",
                "risk_score": 12,
                "title": "Air-gapped WORM-locked AWS Backup vaults and validated semi-annual DR cutover drills.",
                "explanation": "Recovery and business continuity satisfy RC.RP-01. Production snapshots replicate daily to WORM-locked compliance vaults with 90-day retention. Semi-annual drills demonstrate actual 47-minute RTO (well under 2-hour target) with 0 transaction data loss.",
                "missing_requirements": "",
                "recommendation": "Conduct cross-region failover drill simulating catastrophic AWS primary region outage.",
                "evidence_chunk_idx": 2,
                "evidence_quote": "production database snapshots and object store archives are replicated daily to an isolated, air-gapped AWS Backup Vault protected by AWS Backup Vault Lock in Compliance Mode (Write-Once-Read-Many / WORM)...",
                "confidence": 0.95,
                "risk_l": 1, "risk_i": 3, "risk_gap": 0.12,
                "review_action": "APPROVE",
                "reviewed": True,
                "reviewer_comments": "Q1 2026 failover test logs reviewed. Compliant with NIST CSF RC.RP-01.",
            },
            {
                "document": doc_dr,
                "control": get_ctrl("ID.RA-01"),
                "status": "PASS",
                "severity": "LOW",
                "risk_score": 18,
                "title": "Continuous Qualys vulnerability scanning and enforced 14-day SLA on critical CVEs.",
                "explanation": "Vulnerability management adheres to ID.RA-01 with weekly perimeter scans and continuous cloud agent monitoring. Critical CVEs mandate remediation within 14 calendar days via automated ticketing.",
                "missing_requirements": "",
                "recommendation": "Maintain weekly perimeter scanning cadence and monitor mean time to patch (MTTP) metrics.",
                "evidence_chunk_idx": 4,
                "evidence_quote": "Qualys Cloud Agents perform continuous vulnerability assessment across all cloud compute instances. External network perimeters are scanned weekly. Critical vulnerabilities (CVSS >= 9.0) mandate remediation within 14 calendar days...",
                "confidence": 0.88,
                "risk_l": 2, "risk_i": 3, "risk_gap": 0.22,
                "review_action": "MARK_REVIEWED",
                "reviewed": True,
                "reviewer_comments": "Attested during annual cyber risk assessment review cycle.",
            },
        ]

        created_findings = []
        for item in findings_data:
            doc = item["document"]
            ctrl = item["control"]

            finding = db.query(Finding).filter(
                Finding.document_id == doc.id,
                Finding.control_id == ctrl.id,
            ).first()

            decision_status = "PENDING"
            if item["review_action"] == "APPROVE":
                decision_status = "APPROVED"
            elif item["review_action"] == "MODIFY":
                decision_status = "MODIFIED"
            elif item["review_action"] == "MARK_REVIEWED":
                decision_status = "REVIEWED"

            if not finding:
                finding = Finding(
                    document_id=doc.id,
                    control_id=ctrl.id,
                    title=item["title"],
                    status=item["status"],
                    severity=item["severity"],
                    risk_score=item["risk_score"],
                    confidence=item["confidence"],
                    explanation=item["explanation"],
                    missing_requirements=item.get("missing_requirements", ""),
                    recommendation=item["recommendation"],
                    reviewer_decision=decision_status,
                    reviewer_comments=item["reviewer_comments"],
                )
                db.add(finding)
                db.commit()
                db.refresh(finding)

                # Grounded Evidence Link
                chunk = db.query(DocumentChunk).filter(
                    DocumentChunk.document_id == doc.id,
                    DocumentChunk.chunk_index == item["evidence_chunk_idx"]
                ).first()

                if chunk:
                    evidence = Evidence(
                        finding_id=finding.id,
                        document_id=doc.id,
                        page_number=chunk.page_number,
                        section=chunk.section_title,
                        snippet=item["evidence_quote"],
                        confidence=item["confidence"],
                    )
                    db.add(evidence)

                # Risk Assessment Record
                ra = RiskAssessment(
                    finding_id=finding.id,
                    likelihood=item["risk_l"],
                    impact=item["risk_i"],
                    control_gap=item["risk_gap"],
                    confidence=item["confidence"],
                    calculated_score=item["risk_score"],
                    classification=item["severity"],
                    rationale=f"Assessed {item['severity']} risk with Likelihood {item['risk_l']}/5 and Impact {item['risk_i']}/5 based on control deficiency gap of {item['risk_gap'] * 100:.0f}%.",
                )
                db.add(ra)

                # Review Record (if reviewed)
                if item.get("reviewed"):
                    rev = Review(
                        finding_id=finding.id,
                        reviewer_id=None,
                        action=item["review_action"],
                        comments=item["reviewer_comments"],
                    )
                    db.add(rev)

                # Remediation Task (if specified)
                rem_def = item.get("remediation")
                if rem_def:
                    due_date = date.today() + timedelta(days=rem_def["days_due"])
                    runbook_json = json.dumps([
                        {"step": i + 1, "action": s, "target_phase": "Remediation & Testing"}
                        for i, s in enumerate(rem_def["steps"])
                    ])
                    task = RemediationTask(
                        finding_id=finding.id,
                        title=rem_def["title"],
                        problem_statement=rem_def["problem_statement"],
                        recommended_action=rem_def["recommended_action"],
                        implementation_steps=runbook_json,
                        expected_outcome=rem_def["expected_outcome"],
                        priority=rem_def["priority"],
                        status=rem_def["status"],
                        assigned_to=rem_def["assigned_to"],
                        due_date=due_date,
                    )
                    db.add(task)

                db.commit()

            created_findings.append(finding)

        if verbose:
            print(f"  -> Generated {len(created_findings)} compliance findings with grounded evidence and risk profiles.")

        # Step 5: Seed Completed Remediation Task for historical analytics
        if verbose:
            print("[Step 5/8] Seeding completed & verified remediation tasks for analytics...")
        pass_finding = db.query(Finding).filter(Finding.status == "PASS").first()
        if pass_finding:
            existing_completed = db.query(RemediationTask).filter(
                RemediationTask.finding_id == pass_finding.id,
                RemediationTask.status == "VERIFIED",
            ).first()
            if not existing_completed:
                comp_task = RemediationTask(
                    finding_id=pass_finding.id,
                    title="Validate KMS Key Rotation and IAM Dual Custody",
                    problem_statement="Periodic audit required to verify automated AWS KMS cryptographic key rotation and IAM dual custody isolation.",
                    recommended_action="Execute automated verification script against AWS KMS APIs and audit repository.",
                    implementation_steps=json.dumps([
                        {"step": 1, "action": "Query AWS KMS API to verify automated key rotation flag."},
                        {"step": 2, "action": "Review IAM dual-custody approval logs in audit repository."},
                    ]),
                    expected_outcome="Confirmed 100% active key rotation without administrative gaps.",
                    priority="LOW",
                    status="VERIFIED",
                    assigned_to="secops@veridexa.com",
                    due_date=date.today() - timedelta(days=15),
                )
                db.add(comp_task)
                db.commit()

        # Step 6: Seed Audit Logs for Complete Traceability
        if verbose:
            print("[Step 6/8] Seeding comprehensive audit logs...")
        audit_events = [
            ("SYSTEM", "0", "SYSTEM_SEED", "Seeded verified regulatory controls: NIST CSF 2.0 and DPDP Act 2023."),
            ("DOCUMENT", str(doc_cloud.id), "INGEST", f"Ingested cloud architecture policy: {doc_cloud.filename}"),
            ("DOCUMENT", str(doc_privacy.id), "INGEST", f"Ingested privacy policy: {doc_privacy.filename}"),
            ("ANALYSIS", str(doc_cloud.id), "COMPLIANCE_RUN", "Automated compliance analysis completed for NIST CSF 2.0."),
            ("ANALYSIS", str(doc_privacy.id), "COMPLIANCE_RUN", "Automated compliance analysis completed for DPDP Act 2023."),
            ("REVIEW", "1", "APPROVE", "Lead Auditor approved finding PR.AA-01 (MFA Enforced)."),
            ("REVIEW", "2", "MODIFY", "Compliance Officer modified finding DE.CM-01 to PARTIAL."),
            ("REMEDIATION", "1", "STATUS_CHANGE", "Remediation task status transitioned from OPEN to IN_PROGRESS."),
        ]

        for entity_type, entity_id, action, details in audit_events:
            audit = AuditLog(
                user_id=None,
                entity_type=entity_type,
                entity_id=entity_id,
                action=action,
                details=details,
                created_at=datetime.now(timezone.utc) - timedelta(minutes=15),
            )
            db.add(audit)
        db.commit()

        # Step 7: Pre-generate Executive PDF Compliance Reports
        if verbose:
            print("[Step 7/8] Generating pre-compiled executive PDF compliance reports...")

        # Report 1: Multi-framework Enterprise Executive Report
        r1_title = "Enterprise Regulatory Compliance & Risk Attestation Report 2026"
        r1 = db.query(Report).filter(Report.title == r1_title).first()
        if not r1:
            try:
                r1_filename = f"report_executive_audit_{uuid.uuid4().hex[:8]}.pdf"
                r1_path = os.path.join(STORAGE_REPORTS_DIR, r1_filename)

                meta1 = generate_compliance_pdf(
                    db=db,
                    output_path=r1_path,
                    document_id=None,
                    framework_code=None,
                    title=r1_title,
                )

                report_entry = Report(
                    title=r1_title,
                    file_path=r1_path,
                    document_id=None,
                    framework_id=None,
                    report_type="EXECUTIVE_AUDIT",
                    compliance_score=meta1["overall_score"],
                    summary=f"Automated multi-framework compliance audit spanning NIST CSF 2.0 and DPDP Act 2023. Overall Score: {meta1['overall_score']}%.",
                )
                db.add(report_entry)
                db.commit()
                if verbose:
                    print(f"  -> Generated: {r1_title} ({meta1['file_size'] / 1024:.1f} KB, Score: {meta1['overall_score']}%)")
            except Exception as e:
                print(f"Warning: Failed to generate demo PDF report 1: {e}")

        # Report 2: Targeted DPDP 2023 Statutory Report
        if dpdp_fw:
            r2_title = "India DPDP Act 2023 Statutory Privacy Gap Assessment"
            r2 = db.query(Report).filter(Report.title == r2_title).first()
            if not r2:
                try:
                    r2_filename = f"report_dpdp_privacy_{uuid.uuid4().hex[:8]}.pdf"
                    r2_path = os.path.join(STORAGE_REPORTS_DIR, r2_filename)

                    meta2 = generate_compliance_pdf(
                        db=db,
                        output_path=r2_path,
                        document_id=doc_privacy.id,
                        framework_code="DPDP_ACT_2023",
                        title=r2_title,
                    )

                    report_entry = Report(
                        title=r2_title,
                        file_path=r2_path,
                        document_id=doc_privacy.id,
                        framework_id=dpdp_fw.id,
                        report_type="FRAMEWORK_SPECIFIC",
                        compliance_score=meta2["overall_score"],
                        summary=f"Statutory privacy compliance evaluation under India DPDP Act 2023. Overall Score: {meta2['overall_score']}%.",
                    )
                    db.add(report_entry)
                    db.commit()
                    if verbose:
                        print(f"  -> Generated: {r2_title} ({meta2['file_size'] / 1024:.1f} KB, Score: {meta2['overall_score']}%)")
                except Exception as e:
                    print(f"Warning: Failed to generate demo PDF report 2: {e}")

        if verbose:
            print("\n[Step 8/8] Enterprise Demo Dataset successfully seeded!")
            print("=" * 70)
            print("SUMMARY OF SEEDED ENTERPRISE DATASET:")
            print(f" - Documents: {db.query(Document).count()} active compliance policy documents")
            print(f" - Evidence Chunks: {db.query(DocumentChunk).count()} embedded semantic chunks")
            print(f" - Frameworks: {db.query(Framework).count()} regulatory standards")
            print(f" - Controls: {db.query(Control).count()} authoritative controls")
            print(f" - Findings: {db.query(Finding).count()} grounded compliance findings")
            print(f" - Risk Assessments: {db.query(RiskAssessment).count()} risk scorecards")
            print(f" - Remediation Tasks: {db.query(RemediationTask).count()} active runbooks")
            print(f" - Human Reviews: {db.query(Review).count()} immutable review entries")
            print(f" - Audit Logs: {db.query(AuditLog).count()} tamper-evident audit records")
            print(f" - Generated Reports: {db.query(Report).count()} executive PDF compliance reports")
            print("=" * 70)

        return {
            "success": True,
            "documents_count": db.query(Document).count(),
            "findings_count": db.query(Finding).count(),
            "remediation_tasks_count": db.query(RemediationTask).count(),
            "reports_count": db.query(Report).count(),
        }

    finally:
        db.close()


if __name__ == "__main__":
    seed_demo_data(verbose=True)
