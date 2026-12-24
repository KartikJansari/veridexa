"""Seed script for comprehensive, verified NIST CSF 2.0 controls and DPDP Act 2023 statutory requirements."""

from app.core.database import SessionLocal, Base, engine
from app.models.compliance import Framework, Control, Requirement


def seed_frameworks():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # ==========================================
        # 1. NIST CYBERSECURITY FRAMEWORK 2.0
        # ==========================================
        nist = db.query(Framework).filter(Framework.code == "NIST_CSF_2_0").first()
        if not nist:
            nist = Framework(
                code="NIST_CSF_2_0",
                name="NIST Cybersecurity Framework",
                version="2.0",
                description="NIST CSF 2.0 provides guidance to organizations to manage cybersecurity risks across 6 core functions: Govern, Identify, Protect, Detect, Respond, and Recover.",
                category="Cybersecurity & Governance",
            )
            db.add(nist)
            db.commit()
            db.refresh(nist)

        nist_controls = [
            # GOVERN (GV)
            {
                "control_id": "GV.OC-01",
                "title": "Organizational Context and Legal Integration",
                "category": "GOVERN",
                "subcategory": "Organizational Context (GV.OC)",
                "description": "The organizational mission, objectives, stakeholders, and legal, statutory, and regulatory cybersecurity obligations are understood, documented, and integrated into risk management decisions.",
                "guidance": "Review enterprise governance charters, regulatory compliance inventories, and risk register integrations.",
                "requirements": [
                    ("GV.OC-01.1", "Legal, statutory, and regulatory cybersecurity obligations must be formally cataloged and reviewed annually.", True),
                    ("GV.OC-01.2", "Organizational risk tolerance must be established and endorsed by executive leadership.", True),
                ],
            },
            {
                "control_id": "GV.SC-04",
                "title": "Cybersecurity Supply Chain Risk Management",
                "category": "GOVERN",
                "subcategory": "Supply Chain Risk (GV.SC)",
                "description": "Suppliers, customers, and third-party partners are prioritized by criticality and assessed using rigorous cybersecurity risk management processes.",
                "guidance": "Audit vendor contracts for security evaluation schedules, SOC 2 Type II reports, and SLA compliance.",
                "requirements": [
                    ("GV.SC-04.1", "Due diligence and independent third-party audits (e.g. SOC 2 Type II) must be mandated for all critical cloud and software suppliers.", True),
                    ("GV.SC-04.2", "Supplier contracts must specify mandatory security incident notification SLAs and right-to-audit clauses.", True),
                ],
            },
            # IDENTIFY (ID)
            {
                "control_id": "ID.AM-01",
                "title": "Physical and Virtual Asset Inventory",
                "category": "IDENTIFY",
                "subcategory": "Asset Management (ID.AM)",
                "description": "Physical devices, virtual machines, containers, cloud resources, and network components within the organization are inventoried.",
                "guidance": "Inspect automated asset discovery mechanisms, CMDB sync frequency, and rogue device detection.",
                "requirements": [
                    ("ID.AM-01.1", "An automated asset discovery mechanism must update the infrastructure registry continuously.", True),
                    ("ID.AM-01.2", "Unauthorized hardware and shadow cloud instances must be detected and quarantined.", True),
                ],
            },
            {
                "control_id": "ID.RA-01",
                "title": "Vulnerability and Security Risk Assessment",
                "category": "IDENTIFY",
                "subcategory": "Risk Assessment (ID.RA)",
                "description": "Asset vulnerabilities are identified, validated, and recorded using automated vulnerability scanning and risk ranking.",
                "guidance": "Verify vulnerability scanner schedules, CVSS remediation SLAs, and pen test reports.",
                "requirements": [
                    ("ID.RA-01.1", "Automated vulnerability assessments must be executed across all network perimeters at least monthly.", True),
                    ("ID.RA-01.2", "Identified Critical and High vulnerabilities must be remediated according to defined policy timelines.", True),
                ],
            },
            # PROTECT (PR)
            {
                "control_id": "PR.AA-01",
                "title": "Identity Management and Access Control",
                "category": "PROTECT",
                "subcategory": "Identity & Access (PR.AA)",
                "description": "Identities and credentials for authorized users, services, and hardware are managed by the organization with Multi-Factor Authentication.",
                "guidance": "Verify that all privileged accounts enforce MFA, session timeouts are configured, and least privilege is maintained.",
                "requirements": [
                    ("PR.AA-01.1", "Multi-Factor Authentication (MFA) must be enforced across all administrative and remote access points.", True),
                    ("PR.AA-01.2", "Privileged access credentials must be vaulted, rotated periodically, and logged.", True),
                ],
            },
            {
                "control_id": "PR.DS-01",
                "title": "Data Protection at Rest and in Transit",
                "category": "PROTECT",
                "subcategory": "Data Security (PR.DS)",
                "description": "Sensitive and confidential data is protected at rest and in transit using industry-standard cryptographic mechanisms.",
                "guidance": "Review database encryption keys, TLS 1.2+ configuration on public endpoints, and key management SOPs.",
                "requirements": [
                    ("PR.DS-01.1", "Sensitive and personal data at rest must be encrypted using AES-256 or equivalent strong cryptographic standards.", True),
                    ("PR.DS-01.2", "Data in transit across public networks must mandate TLS 1.3 or TLS 1.2 with secure cipher suites.", True),
                ],
            },
            # DETECT (DE)
            {
                "control_id": "DE.CM-01",
                "title": "Continuous Security Monitoring and Telemetry",
                "category": "DETECT",
                "subcategory": "Continuous Monitoring (DE.CM)",
                "description": "Networks, endpoints, and computing environments are continuously monitored to identify potential cybersecurity events and anomalous behaviors.",
                "guidance": "Audit SIEM ingestion rules, retention periods, and alert escalation mechanisms.",
                "requirements": [
                    ("DE.CM-01.1", "Centralized log telemetry and SIEM monitoring must aggregate events across firewalls, servers, and endpoint agents.", True),
                    ("DE.CM-01.2", "Automated alert thresholds must trigger immediate notification upon detection of unauthorized privilege escalation.", True),
                ],
            },
            # RESPOND (RS)
            {
                "control_id": "RS.MA-01",
                "title": "Incident Management and Response SOP",
                "category": "RESPOND",
                "subcategory": "Incident Management (RS.MA)",
                "description": "Incident response procedures are executed during and after a detected cybersecurity event to ensure containment and mitigation.",
                "guidance": "Review Incident Response Plan, on-call schedules, and annual tabletop exercise logs.",
                "requirements": [
                    ("RS.MA-01.1", "An approved Incident Response SOP must define operational roles, escalation pathways, and containment strategies.", True),
                    ("RS.MA-01.2", "Incident containment runbooks must be tested and reviewed through annual tabletop exercises.", False),
                ],
            },
            {
                "control_id": "RS.CO-02",
                "title": "Incident Communication and Regulatory Reporting",
                "category": "RESPOND",
                "subcategory": "Communication (RS.CO)",
                "description": "Incidents are reported to stakeholders, legal counsel, and regulatory authorities according to statutory notification timelines.",
                "guidance": "Verify regulatory reporting timelines (e.g. CERT-In 6-hour incident report direction).",
                "requirements": [
                    ("RS.CO-02.1", "Mandatory escalation runbooks must ensure security incidents are communicated to regulatory authorities within statutory timelines.", True),
                ],
            },
            # RECOVER (RC)
            {
                "control_id": "RC.RP-01",
                "title": "Incident Recovery and Business Continuity",
                "category": "RECOVER",
                "subcategory": "Recovery Planning (RC.RP)",
                "description": "Recovery processes and business continuity procedures are executed and maintained to restore systems affected by cybersecurity incidents.",
                "guidance": "Inspect automated backup configurations, air-gapped snapshots, and RTO/RPO targets.",
                "requirements": [
                    ("RC.RP-01.1", "Automated backup systems must maintain air-gapped or immutable snapshots with verified restoration tests conducted semi-annually.", True),
                ],
            },
        ]

        for ctrl_data in nist_controls:
            ctrl = db.query(Control).filter(Control.control_id == ctrl_data["control_id"]).first()
            if not ctrl:
                ctrl = Control(
                    framework_id=nist.id,
                    control_id=ctrl_data["control_id"],
                    title=ctrl_data["title"],
                    category=ctrl_data["category"],
                    subcategory=ctrl_data["subcategory"],
                    description=ctrl_data["description"],
                    guidance=ctrl_data["guidance"],
                )
                db.add(ctrl)
                db.flush()

            for req_code, req_text, req_mandatory in ctrl_data["requirements"]:
                req = db.query(Requirement).filter(
                    Requirement.control_id == ctrl.id,
                    Requirement.req_code == req_code
                ).first()
                if not req:
                    db.add(Requirement(
                        control_id=ctrl.id,
                        req_code=req_code,
                        text=req_text,
                        mandatory=req_mandatory,
                    ))

        # ==========================================
        # 2. INDIA DPDP ACT 2023
        # ==========================================
        dpdp = db.query(Framework).filter(Framework.code == "DPDP_ACT_2023").first()
        if not dpdp:
            dpdp = Framework(
                code="DPDP_ACT_2023",
                name="India Digital Personal Data Protection Act",
                version="2023",
                description="Statutory obligations for Data Fiduciaries governing lawful processing, consent, security safeguards, breach reporting, and data principal rights under DPDP Act 2023.",
                category="Data Privacy & Protection",
            )
            db.add(dpdp)
            db.commit()
            db.refresh(dpdp)

        dpdp_controls = [
            {
                "control_id": "DPDP-SEC-5",
                "title": "Notice Prior to Requesting Consent",
                "category": "NOTICE_CONSENT",
                "subcategory": "Section 5 DPDP",
                "description": "Every request for consent must be preceded by or accompanied with an itemized notice stating the personal data to be collected, specific purpose of processing, manner of exercising rights, and grievance complaint contact.",
                "guidance": "Audit signup pages, cookies/consent banners, and privacy policy notices for clarity and regional language availability.",
                "requirements": [
                    ("DPDP-SEC-5.1", "Notice must be provided in clear, accessible language specifying personal data items and purpose of processing.", True),
                    ("DPDP-SEC-5.2", "Notice must clearly specify how Data Principals may exercise rights and file complaints with the Data Protection Board.", True),
                ],
            },
            {
                "control_id": "DPDP-SEC-6",
                "title": "Lawful Consent and Digital Withdrawal Ease",
                "category": "NOTICE_CONSENT",
                "subcategory": "Section 6 DPDP",
                "description": "Consent must be free, specific, informed, unconditional, and unambiguous with clear affirmative action. The Data Principal must have the right to withdraw consent at any time with the same ease with which consent was given.",
                "guidance": "Check that consent is not bundled with service terms, and that digital self-service withdrawal is provided in user settings.",
                "requirements": [
                    ("DPDP-SEC-6.1", "Consent must not be bundled with service agreements or made a condition beyond necessary processing purposes.", True),
                    ("DPDP-SEC-6.2", "Withdrawal of consent must be accessible electronically with the same ease with which consent was given.", True),
                ],
            },
            {
                "control_id": "DPDP-SEC-8.5",
                "title": "Reasonable Security Safeguards",
                "category": "SECURITY_SAFEGUARDS",
                "subcategory": "Section 8(5) DPDP",
                "description": "A Data Fiduciary must protect personal data in its possession or under its control by taking reasonable technical and operational security safeguards to prevent personal data breaches.",
                "guidance": "Verify encryption of customer databases, access control restrictions, and vulnerability patch management.",
                "requirements": [
                    ("DPDP-SEC-8.5.1", "Appropriate technical and organizational measures (encryption, access controls, monitoring) must be implemented to prevent breaches.", True),
                ],
            },
            {
                "control_id": "DPDP-SEC-8.6",
                "title": "Personal Data Breach Notification",
                "category": "BREACH_MANAGEMENT",
                "subcategory": "Section 8(6) DPDP",
                "description": "In case of a personal data breach, the Data Fiduciary shall give the Data Protection Board and each affected Data Principal intimate notification in the prescribed form and manner without delay.",
                "guidance": "Ensure organization incident escalation runbooks integrate rapid notification to the Board and affected users.",
                "requirements": [
                    ("DPDP-SEC-8.6.1", "Incident response procedures must mandate immediate notification to the Data Protection Board of India.", True),
                    ("DPDP-SEC-8.6.2", "Affected Data Principals must be directly notified of the breach nature, impact, and remediation steps.", True),
                ],
            },
            {
                "control_id": "DPDP-SEC-8.7",
                "title": "Purpose Fulfillment and Mandatory Data Erasure",
                "category": "DATA_LIFECYCLE",
                "subcategory": "Section 8(7) DPDP",
                "description": "A Data Fiduciary shall erase personal data upon the Data Principal withdrawing consent or as soon as it is reasonable to assume that the specified purpose is no longer being served.",
                "guidance": "Review automated data retention and purge schedules across production and backup databases.",
                "requirements": [
                    ("DPDP-SEC-8.7.1", "Automated data retention schedules and cryptographic deletion must trigger upon purpose completion or consent withdrawal.", True),
                ],
            },
            {
                "control_id": "DPDP-SEC-9",
                "title": "Processing of Personal Data of Children",
                "category": "SPECIAL_CATEGORIES",
                "subcategory": "Section 9 DPDP",
                "description": "Before processing personal data of a child (under 18), verifiable consent of the parent or lawful guardian must be obtained. Tracking, behavioral monitoring, or targeted advertising directed at children is prohibited.",
                "guidance": "Verify age gating mechanisms and verifiable parental consent verification procedures.",
                "requirements": [
                    ("DPDP-SEC-9.1", "Verifiable parental consent mechanism must be enforced before processing personal data of individuals under 18.", True),
                    ("DPDP-SEC-9.2", "Prohibition on tracking, behavioral monitoring, or targeted advertising directed at children.", True),
                ],
            },
            {
                "control_id": "DPDP-SEC-10",
                "title": "Significant Data Fiduciary and DPO Appointment",
                "category": "ORGANIZATIONAL_GOVERNANCE",
                "subcategory": "Section 10 DPDP",
                "description": "Significant Data Fiduciaries must appoint a Data Protection Officer based in India, engage an independent Data Auditor, and conduct periodic Data Protection Impact Assessments.",
                "guidance": "Verify DPO employment charter, independence, and annual DPIA documentation.",
                "requirements": [
                    ("DPDP-SEC-10.1", "A resident Data Protection Officer (DPO) based in India must be appointed, reporting directly to executive governance.", True),
                    ("DPDP-SEC-10.2", "Periodic Data Protection Impact Assessments (DPIA) and independent data audits must be formally conducted.", True),
                ],
            },
            {
                "control_id": "DPDP-SEC-12",
                "title": "Right to Correction and Erasure of Personal Data",
                "category": "DATA_PRINCIPAL_RIGHTS",
                "subcategory": "Section 12 DPDP",
                "description": "A Data Principal shall have the right to correction, completion, updating, and erasure of their personal data processed by the Data Fiduciary.",
                "guidance": "Check customer self-service interface or DSR request fulfillment SLA.",
                "requirements": [
                    ("DPDP-SEC-12.1", "Data Principals must be provided accessible mechanisms to request correction, completion, and erasure of personal data.", True),
                ],
            },
            {
                "control_id": "DPDP-SEC-13",
                "title": "Right of Grievance Redressal Mechanism",
                "category": "DATA_PRINCIPAL_RIGHTS",
                "subcategory": "Section 13 DPDP",
                "description": "A Data Fiduciary shall provide readily accessible grievance redressal mechanisms and respond to grievances within specified statutory resolution timelines.",
                "guidance": "Inspect website footer and customer settings for Grievance Officer email, address, and response turnaround SLA.",
                "requirements": [
                    ("DPDP-SEC-13.1", "A designated Grievance Officer with published contact information must resolve user complaints within defined SLAs.", True),
                ],
            },
        ]

        for ctrl_data in dpdp_controls:
            ctrl = db.query(Control).filter(Control.control_id == ctrl_data["control_id"]).first()
            if not ctrl:
                ctrl = Control(
                    framework_id=dpdp.id,
                    control_id=ctrl_data["control_id"],
                    title=ctrl_data["title"],
                    category=ctrl_data["category"],
                    subcategory=ctrl_data["subcategory"],
                    description=ctrl_data["description"],
                    guidance=ctrl_data["guidance"],
                )
                db.add(ctrl)
                db.flush()

            for req_code, req_text, req_mandatory in ctrl_data["requirements"]:
                req = db.query(Requirement).filter(
                    Requirement.control_id == ctrl.id,
                    Requirement.req_code == req_code
                ).first()
                if not req:
                    db.add(Requirement(
                        control_id=ctrl.id,
                        req_code=req_code,
                        text=req_text,
                        mandatory=req_mandatory,
                    ))

        db.commit()
        print(f"Successfully seeded Frameworks and Controls: NIST CSF 2.0 ({len(nist_controls)} controls) and DPDP 2023 ({len(dpdp_controls)} controls).")

    except Exception as e:
        db.rollback()
        print(f"Error seeding frameworks: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_frameworks()
