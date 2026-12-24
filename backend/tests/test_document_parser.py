import sys
import os
import io

# Add backend directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from app.main import app
import pymupdf as fitz
from docx import Document as DocxDoc

client = TestClient(app)


def create_sample_pdf() -> bytes:
    """Generate in-memory 2-page sample PDF with headers."""
    doc = fitz.open()
    
    # Page 1: Identity and Access Control
    page1 = doc.new_page()
    page1.insert_text((50, 72), "SECTION 1.0: ACCESS CONTROL POLICY", fontsize=14)
    page1.insert_text(
        (50, 110),
        "All administrative access to internal production environments requires Multi-Factor Authentication (MFA).\n"
        "Session timeout is strictly enforced after 15 minutes of inactivity.\n"
        "Passwords must be at least 14 characters and rotated annually.",
        fontsize=10
    )

    # Page 2: Incident Response Timelines
    page2 = doc.new_page()
    page2.insert_text((50, 72), "SECTION 2.0: SECURITY INCIDENT TIMELINES", fontsize=14)
    page2.insert_text(
        (50, 110),
        "Confirmed security breaches affecting personal data must be escalated to the Incident Response Lead within 1 hour.\n"
        "Statutory regulatory notifications must be completed in accordance with CERT-In and DPDP mandates without undue delay.",
        fontsize=10
    )

    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def create_sample_docx() -> bytes:
    """Generate in-memory DOCX with heading and table."""
    doc = DocxDoc()
    doc.add_heading("Corporate Data Privacy Operational Procedure", level=1)
    doc.add_paragraph("This operational guideline implements Section 6 and Section 8 of the DPDP Act 2023.")
    
    doc.add_heading("Section 4: Data Subject Consent Management", level=2)
    doc.add_paragraph(
        "Data Principals must be presented with an itemized notice prior to processing personal data. "
        "The withdrawal of consent must be accessible digitally via the user account preference settings."
    )

    # Add a table
    table = doc.add_table(rows=1, cols=2)
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = "Control Requirement"
    hdr_cells[1].text = "Current Status"
    row = table.add_row().cells
    row[0].text = "DPDP Consent Withdrawal"
    row[1].text = "Implemented via Self-Serve Web Portal"

    bio = io.BytesIO()
    doc.save(bio)
    return bio.getvalue()


def create_sample_txt() -> bytes:
    """Generate in-memory text document with sections."""
    text = (
        "SECTION 1: THIRD-PARTY RISK OVERSIGHT\n\n"
        "The organization maintains an annual third-party risk assessment policy.\n"
        "Tier-1 vendors must supply independent SOC 2 Type II attestation reports on an annual basis.\n\n"
        "SECTION 2: CRYPTOGRAPHIC KEY PROTECTION\n\n"
        "All customer data at rest must be encrypted with AES-256 keys managed in Hardware Security Modules (HSM).\n"
    )
    return text.encode("utf-8")


def test_upload_and_parse_pdf():
    pdf_bytes = create_sample_pdf()
    files = {
        "file": ("Enterprise_Access_Policy.pdf", pdf_bytes, "application/pdf")
    }
    data = {"description": "Sample enterprise access and breach SOP"}

    response = client.post("/api/documents/upload", files=files, data=data)
    assert response.status_code == 201, f"PDF upload failed: {response.text}"
    resp_json = response.json()
    assert resp_json["file_type"] == "pdf"
    assert resp_json["page_count"] == 2
    assert resp_json["chunks_count"] >= 2
    assert "sha256_hash" in resp_json
    doc_id = resp_json["id"]
    print(f"PASS: Uploaded and parsed PDF #{doc_id}: {resp_json['page_count']} pages, {resp_json['chunks_count']} chunks.")

    # Inspect document details and chunks
    detail_resp = client.get(f"/api/documents/{doc_id}")
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert len(detail["chunks"]) == resp_json["chunks_count"]
    # Check that chunks retain page numbers
    page_numbers = [c["page_number"] for c in detail["chunks"]]
    assert 1 in page_numbers
    assert 2 in page_numbers
    print(f"PASS: Verified PDF chunks have exact page numbers: {page_numbers}")
    return doc_id


def test_upload_and_parse_docx():
    docx_bytes = create_sample_docx()
    files = {
        "file": ("DPDP_Operational_Procedure.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    }
    response = client.post("/api/documents/upload", files=files)
    assert response.status_code == 201, f"DOCX upload failed: {response.text}"
    resp_json = response.json()
    assert resp_json["file_type"] == "docx"
    assert resp_json["chunks_count"] >= 1
    doc_id = resp_json["id"]
    print(f"PASS: Uploaded and parsed DOCX #{doc_id}: {resp_json['chunks_count']} chunks.")
    return doc_id


def test_upload_and_parse_txt():
    txt_bytes = create_sample_txt()
    files = {
        "file": ("Vendor_Risk_Management.txt", txt_bytes, "text/plain")
    }
    response = client.post("/api/documents/upload", files=files)
    assert response.status_code == 201, f"TXT upload failed: {response.text}"
    resp_json = response.json()
    assert resp_json["file_type"] == "txt"
    assert resp_json["chunks_count"] >= 1
    doc_id = resp_json["id"]
    print(f"PASS: Uploaded and parsed TXT #{doc_id}: {resp_json['chunks_count']} chunks.")
    return doc_id


def test_security_validations():
    # 1. Reject disallowed extension
    files = {
        "file": ("malicious_script.exe", b"MZ\x90\x00\x03", "application/octet-stream")
    }
    response = client.post("/api/documents/upload", files=files)
    assert response.status_code == 400
    assert "Unsupported file format" in response.json()["detail"]
    print("PASS: Rejected file with unauthorized extension .exe with 400 Bad Request.")


def test_document_deletion(doc_id: int):
    del_resp = client.delete(f"/api/documents/{doc_id}")
    assert del_resp.status_code == 200
    # Verify 404 on subsequent get
    assert client.get(f"/api/documents/{doc_id}").status_code == 404
    print(f"PASS: Successfully deleted document #{doc_id} and verified 404 cleanup.")


if __name__ == "__main__":
    print("--- RUNNING VERIDEXA DOCUMENT PARSER & UPLOAD TEST SUITE ---")
    pdf_id = test_upload_and_parse_pdf()
    docx_id = test_upload_and_parse_docx()
    txt_id = test_upload_and_parse_txt()
    test_security_validations()
    test_document_deletion(txt_id)
    print("ALL DOCUMENT PARSER TESTS PASSED SUCCESSFULLY!")
