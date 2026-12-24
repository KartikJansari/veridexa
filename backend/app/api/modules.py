import os
import json
import uuid
import shutil
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form, status
from fastapi.responses import FileResponse, Response, StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.core.database import get_db
from app.models.compliance import Framework, Control, Requirement
from app.models.document import Document, DocumentChunk
from app.models.finding import Finding, Evidence, RiskAssessment
from app.models.workflow import RemediationTask, Review, Report
from app.models.user import AuditLog
from app.services.document_parser import (
    validate_file_metadata,
    sanitize_filename,
    process_document,
)
from app.services.rag_engine import (
    embed_document_chunks,
    embed_all_unembedded_chunks,
    semantic_search,
    match_controls_to_document,
)
from app.services.ai_provider import get_ai_status, update_ai_config
from app.services.compliance_analyzer import (
    analyze_document_compliance,
    analyze_document_compliance_stream,
)
from app.services.review_engine import (
    process_finding_review,
    get_finding_review_history,
    get_review_queue_findings,
    validate_reviewer_action,
)
from app.services.remediation_engine import (
    create_remediation_task_for_finding,
    batch_generate_remediation_tasks,
    update_remediation_task,
    generate_prescriptive_remediation_plan,
)
from app.services.risk_engine import (
    calculate_risk_score,
    assess_finding_risk,
    batch_assess_document_findings,
    get_active_risk_config,
    update_active_risk_config,
    RiskConfig,
)
from app.services.report_generator import generate_compliance_pdf
from app.services.blob_storage import is_blob_enabled, upload_blob, download_blob, delete_blob

router = APIRouter(tags=["Modules"])

if os.environ.get("VERCEL"):
    STORAGE_DIR = "/tmp/veridexa/documents"
    STORAGE_REPORTS_DIR = "/tmp/veridexa/reports"
else:
    STORAGE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "storage", "documents"))
    STORAGE_REPORTS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "storage", "reports"))

os.makedirs(STORAGE_DIR, exist_ok=True)
os.makedirs(STORAGE_REPORTS_DIR, exist_ok=True)


# --- DOCUMENTS ---
@router.get("/documents")
def list_documents(db: Session = Depends(get_db)):
    docs = db.query(Document).order_by(desc(Document.created_at)).all()
    return [
        {
            "id": d.id,
            "filename": d.filename,
            "file_type": d.file_type,
            "file_size": d.file_size,
            "status": d.status,
            "page_count": d.page_count,
            "sha256_hash": d.sha256_hash,
            "created_at": d.created_at.isoformat(),
            "chunks_count": len(d.chunks),
            "findings_count": len(d.findings),
        }
        for d in docs
    ]


@router.post("/documents/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    description: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    """Secure document upload endpoint for PDF, DOCX, and TXT files."""
    original_filename = file.filename or "unnamed_document.txt"
    clean_filename = sanitize_filename(original_filename)

    # Read content to check size and validate
    contents = await file.read()
    file_size = len(contents)
    file_ext = validate_file_metadata(clean_filename, file_size)

    # Generate unique storage filename to prevent collisions and overwrite attacks
    unique_storage_name = f"{uuid.uuid4().hex}_{clean_filename}"
    storage_path = os.path.join(STORAGE_DIR, unique_storage_name)

    # Save to disk securely
    try:
        with open(storage_path, "wb") as f:
            f.write(contents)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to persist file: {str(e)}"
        )

    # Parse document and extract hierarchical chunks with page/section citations
    try:
        parsed_doc = process_document(storage_path, clean_filename)
    except Exception as e:
        # Clean up file on parse failure
        if os.path.exists(storage_path):
            os.remove(storage_path)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Error extracting text and metadata from document: {str(e)}"
        )

    # Optionally persist raw file in Vercel Blob for serverless durability
    persisted_path = storage_path
    if is_blob_enabled():
        try:
            mime_map = {
                "pdf": "application/pdf",
                "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                "txt": "text/plain",
            }
            persisted_path = upload_blob(
                f"documents/{unique_storage_name}",
                contents,
                content_type=mime_map.get(file_ext, "application/octet-stream"),
            )
            if os.path.exists(storage_path):
                os.remove(storage_path)
        except Exception as e:
            print(f"Warning: Vercel Blob upload failed, keeping local path: {e}")

    # Persist Document record
    uploader_id = None

    db_document = Document(
        user_id=uploader_id,
        filename=clean_filename,
        file_path=persisted_path,
        file_type=file_ext,
        file_size=file_size,
        status="PROCESSED",
        sha256_hash=parsed_doc.sha256_hash,
        page_count=parsed_doc.page_count,
        description=description or f"Uploaded {file_ext.upper()} document.",
    )
    db.add(db_document)
    db.commit()
    db.refresh(db_document)

    # Persist Chunks
    for chunk in parsed_doc.chunks:
        db_chunk = DocumentChunk(
            document_id=db_document.id,
            chunk_index=chunk.chunk_index,
            page_number=chunk.page_number,
            section_title=chunk.section_title,
            content=chunk.content,
            token_count=chunk.token_count,
        )
        db.add(db_chunk)

    # Audit Log
    db.add(AuditLog(
        user_id=uploader_id,
        entity_type="DOCUMENT",
        entity_id=str(db_document.id),
        action="UPLOAD",
        details=f"Uploaded and parsed '{clean_filename}' ({parsed_doc.page_count} pages, {len(parsed_doc.chunks)} chunks, SHA256: {parsed_doc.sha256_hash[:12]}...).",
    ))
    db.commit()

    # Phase 4: Auto-generate dense vector embeddings for RAG retrieval
    embedded_count = 0
    try:
        embedded_count = embed_document_chunks(db, db_document.id)
    except Exception as e:
        print(f"Warning: Failed to generate embeddings for document {db_document.id}: {e}")

    return {
        "id": db_document.id,
        "filename": db_document.filename,
        "file_type": db_document.file_type,
        "file_size": db_document.file_size,
        "status": db_document.status,
        "page_count": db_document.page_count,
        "sha256_hash": db_document.sha256_hash,
        "chunks_count": len(parsed_doc.chunks),
        "embedded_chunks": embedded_count,
        "created_at": db_document.created_at.isoformat(),
        "message": f"Successfully parsed {parsed_doc.page_count} pages into {len(parsed_doc.chunks)} evidence chunks with vector embeddings."
    }


@router.get("/documents/{document_id}")
def get_document(document_id: int, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    chunks_data = [
        {
            "id": c.id,
            "chunk_index": c.chunk_index,
            "page_number": c.page_number,
            "section_title": c.section_title,
            "content": c.content,
            "token_count": c.token_count,
        }
        for c in doc.chunks
    ]

    return {
        "id": doc.id,
        "filename": doc.filename,
        "file_path": doc.file_path,
        "file_type": doc.file_type,
        "file_size": doc.file_size,
        "status": doc.status,
        "page_count": doc.page_count,
        "sha256_hash": doc.sha256_hash,
        "description": doc.description,
        "created_at": doc.created_at.isoformat(),
        "chunks_count": len(doc.chunks),
        "chunks": chunks_data,
        "findings": [
            {
                "id": f.id,
                "title": f.title,
                "status": f.status,
                "severity": f.severity,
                "risk_score": f.risk_score,
            }
            for f in doc.findings
        ],
    }


@router.delete("/documents/{document_id}")
def delete_document(document_id: int, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    file_path = doc.file_path
    filename = doc.filename

    # Delete from DB (cascading chunks and findings)
    db.delete(doc)

    # Audit log
    db.add(AuditLog(
        entity_type="DOCUMENT",
        entity_id=str(document_id),
        action="DELETE",
        details=f"Deleted document '{filename}' and associated chunks/findings.",
    ))
    db.commit()

    # Safely remove stored file (Blob or disk)
    if file_path and file_path.startswith("http"):
        delete_blob(file_path)
    elif file_path and os.path.exists(file_path):
        try:
            os.remove(file_path)
        except Exception:
            pass

    return {"message": f"Document '{filename}' successfully deleted."}


# --- FRAMEWORKS & CONTROLS ---
@router.get("/frameworks")
def list_frameworks(db: Session = Depends(get_db)):
    frameworks = db.query(Framework).all()
    results = []
    for fw in frameworks:
        categories = sorted(list(set(c.category for c in fw.controls if c.category)))
        results.append({
            "id": fw.id,
            "code": fw.code,
            "name": fw.name,
            "version": fw.version,
            "description": fw.description,
            "category": fw.category,
            "controls_count": len(fw.controls),
            "categories": categories,
        })
    return results


@router.get("/frameworks/{framework_id}")
def get_framework(framework_id: int, db: Session = Depends(get_db)):
    fw = db.query(Framework).filter(Framework.id == framework_id).first()
    if not fw:
        raise HTTPException(status_code=404, detail="Framework not found")
    
    controls_data = [
        {
            "id": c.id,
            "control_id": c.control_id,
            "title": c.title,
            "category": c.category,
            "subcategory": c.subcategory,
            "description": c.description,
            "guidance": c.guidance,
            "requirements_count": len(c.requirements),
            "requirements": [
                {
                    "id": r.id,
                    "req_code": r.req_code,
                    "text": r.text,
                    "mandatory": r.mandatory,
                }
                for r in c.requirements
            ],
        }
        for c in fw.controls
    ]

    return {
        "id": fw.id,
        "code": fw.code,
        "name": fw.name,
        "version": fw.version,
        "description": fw.description,
        "category": fw.category,
        "controls_count": len(fw.controls),
        "controls": controls_data,
    }


@router.post("/frameworks", status_code=status.HTTP_201_CREATED)
def create_framework(
    data: dict,
    db: Session = Depends(get_db)
):
    code = data.get("code")
    name = data.get("name")
    if not code or not name:
        raise HTTPException(status_code=400, detail="Framework 'code' and 'name' are required.")
    
    existing = db.query(Framework).filter(Framework.code == code).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Framework with code '{code}' already exists.")

    fw = Framework(
        code=code,
        name=name,
        version=data.get("version", "1.0"),
        description=data.get("description", ""),
        category=data.get("category", "Custom Standards"),
    )
    db.add(fw)
    db.commit()
    db.refresh(fw)

    db.add(AuditLog(
        entity_type="FRAMEWORK",
        entity_id=str(fw.id),
        action="CREATE",
        details=f"Registered framework '{fw.name}' ({fw.code} v{fw.version}).",
    ))
    db.commit()

    return {
        "id": fw.id,
        "code": fw.code,
        "name": fw.name,
        "version": fw.version,
        "description": fw.description,
        "category": fw.category,
        "controls_count": 0,
    }


@router.get("/controls")
def list_controls(
    framework_id: Optional[int] = None,
    framework_code: Optional[str] = None,
    category: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Control)
    if framework_id:
        query = query.filter(Control.framework_id == framework_id)
    if framework_code:
        query = query.join(Framework).filter(Framework.code == framework_code)
    if category and category != "ALL":
        query = query.filter(Control.category == category)
    if search:
        s = f"%{search.lower()}%"
        query = query.filter(
            (Control.control_id.ilike(s)) |
            (Control.title.ilike(s)) |
            (Control.description.ilike(s))
        )

    controls = query.all()
    return [
        {
            "id": c.id,
            "framework_id": c.framework_id,
            "framework_code": c.framework.code if c.framework else None,
            "framework_name": c.framework.name if c.framework else None,
            "control_id": c.control_id,
            "title": c.title,
            "category": c.category,
            "subcategory": c.subcategory,
            "description": c.description,
            "guidance": c.guidance,
            "requirements_count": len(c.requirements),
            "requirements": [
                {
                    "id": r.id,
                    "req_code": r.req_code,
                    "text": r.text,
                    "mandatory": r.mandatory,
                }
                for r in c.requirements
            ],
        }
        for c in controls
    ]


@router.get("/controls/{control_id}")
def get_control_detail(control_id: int, db: Session = Depends(get_db)):
    c = db.query(Control).filter(Control.id == control_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Control not found")

    return {
        "id": c.id,
        "framework_id": c.framework_id,
        "framework_code": c.framework.code if c.framework else None,
        "framework_name": c.framework.name if c.framework else None,
        "control_id": c.control_id,
        "title": c.title,
        "category": c.category,
        "subcategory": c.subcategory,
        "description": c.description,
        "guidance": c.guidance,
        "requirements_count": len(c.requirements),
        "requirements": [
            {
                "id": r.id,
                "req_code": r.req_code,
                "text": r.text,
                "mandatory": r.mandatory,
            }
            for r in c.requirements
        ],
    }


@router.post("/controls", status_code=status.HTTP_201_CREATED)
def create_control(
    data: dict,
    db: Session = Depends(get_db)
):
    framework_id = data.get("framework_id")
    control_id_code = data.get("control_id")
    title = data.get("title")
    category = data.get("category")
    description = data.get("description")

    if not all([framework_id, control_id_code, title, category, description]):
        raise HTTPException(status_code=400, detail="framework_id, control_id, title, category, and description are required.")

    ctrl = Control(
        framework_id=framework_id,
        control_id=control_id_code,
        title=title,
        category=category,
        subcategory=data.get("subcategory"),
        description=description,
        guidance=data.get("guidance"),
    )
    db.add(ctrl)
    db.commit()
    db.refresh(ctrl)

    # Optional requirements in creation payload
    reqs_payload = data.get("requirements", [])
    for idx, req_item in enumerate(reqs_payload, 1):
        req_text = req_item.get("text") if isinstance(req_item, dict) else str(req_item)
        req_code = req_item.get("req_code", f"{ctrl.control_id}.{idx}") if isinstance(req_item, dict) else f"{ctrl.control_id}.{idx}"
        req_mand = req_item.get("mandatory", True) if isinstance(req_item, dict) else True
        db.add(Requirement(
            control_id=ctrl.id,
            req_code=req_code,
            text=req_text,
            mandatory=req_mand,
        ))
    if reqs_payload:
        db.commit()
        db.refresh(ctrl)

    db.add(AuditLog(
        entity_type="CONTROL",
        entity_id=str(ctrl.id),
        action="CREATE",
        details=f"Added control '{ctrl.control_id} - {ctrl.title}'.",
    ))
    db.commit()

    return {
        "id": ctrl.id,
        "control_id": ctrl.control_id,
        "title": ctrl.title,
        "category": ctrl.category,
        "requirements_count": len(ctrl.requirements),
    }


@router.get("/requirements")
def list_requirements(control_id: int, db: Session = Depends(get_db)):
    reqs = db.query(Requirement).filter(Requirement.control_id == control_id).all()
    return [
        {
            "id": r.id,
            "control_id": r.control_id,
            "req_code": r.req_code,
            "text": r.text,
            "mandatory": r.mandatory,
            "created_at": r.created_at.isoformat(),
        }
        for r in reqs
    ]


@router.post("/requirements", status_code=status.HTTP_201_CREATED)
def create_requirement(
    data: dict,
    db: Session = Depends(get_db)
):
    control_id = data.get("control_id")
    req_code = data.get("req_code")
    text = data.get("text")
    if not control_id or not req_code or not text:
        raise HTTPException(status_code=400, detail="control_id, req_code, and text are required.")

    req = Requirement(
        control_id=control_id,
        req_code=req_code,
        text=text,
        mandatory=data.get("mandatory", True),
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return {
        "id": req.id,
        "control_id": req.control_id,
        "req_code": req.req_code,
        "text": req.text,
        "mandatory": req.mandatory,
    }


# --- FINDINGS ---
@router.get("/findings")
def list_findings(
    status_filter: Optional[str] = Query(None, alias="status"),
    severity: Optional[str] = None,
    framework_code: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Finding)
    if status_filter:
        query = query.filter(Finding.status == status_filter)
    if severity:
        query = query.filter(Finding.severity == severity)
    if framework_code:
        query = query.join(Control).join(Framework).filter(Framework.code == framework_code)

    findings = query.order_by(desc(Finding.created_at)).all()
    results = []
    for f in findings:
        ev = db.query(Evidence).filter(Evidence.finding_id == f.id).first()
        results.append({
            "id": f.id,
            "control_id": f.control.control_id if f.control else "N/A",
            "control_title": f.control.title if f.control else f.title,
            "framework_code": f.control.framework.code if f.control and f.control.framework else "N/A",
            "document_name": f.document.filename if f.document else "N/A",
            "title": f.title,
            "status": f.status,
            "severity": f.severity,
            "risk_score": f.risk_score,
            "confidence": f.confidence,
            "evidence_location": f"Page {ev.page_number} ({ev.section})" if ev else "No direct citation",
            "reviewer_decision": f.reviewer_decision,
            "created_at": f.created_at.isoformat(),
        })
    return results


@router.get("/findings/{finding_id}")
def get_finding_detail(finding_id: int, db: Session = Depends(get_db)):
    f = db.query(Finding).filter(Finding.id == finding_id).first()
    if not f:
        raise HTTPException(status_code=404, detail="Finding not found")

    evidence_list = [
        {
            "id": e.id,
            "page_number": e.page_number,
            "section": e.section,
            "snippet": e.snippet,
            "confidence": e.confidence,
        }
        for e in f.evidence_items
    ]

    risk = f.risk_assessment
    risk_data = {
        "likelihood": risk.likelihood if risk else 1,
        "impact": risk.impact if risk else 1,
        "control_gap": risk.control_gap if risk else 0.0,
        "confidence": risk.confidence if risk else 0.0,
        "calculated_score": risk.calculated_score if risk else f.risk_score,
        "classification": risk.classification if risk else f.severity,
        "rationale": risk.rationale if risk else "Deterministic calculation based on Likelihood x Impact x Gap",
    } if risk else None

    tasks = [
        {
            "id": t.id,
            "title": t.title,
            "problem_statement": t.problem_statement,
            "recommended_action": t.recommended_action,
            "implementation_steps": t.implementation_steps,
            "expected_outcome": t.expected_outcome,
            "priority": t.priority,
            "status": t.status,
            "assigned_to": t.assigned_to,
            "due_date": t.due_date.isoformat() if t.due_date else None,
        }
        for t in f.remediation_tasks
    ]

    reviews = [
        {
            "id": r.id,
            "action": r.action,
            "comments": r.comments,
            "reviewer_name": r.reviewer.full_name if r.reviewer else "System Reviewer",
            "created_at": r.created_at.isoformat(),
        }
        for r in f.reviews
    ]

    return {
        "id": f.id,
        "title": f.title,
        "framework": f.control.framework.name if f.control and f.control.framework else "N/A",
        "framework_code": f.control.framework.code if f.control and f.control.framework else "N/A",
        "control_id": f.control.control_id if f.control else "N/A",
        "control_title": f.control.title if f.control else "N/A",
        "control_description": f.control.description if f.control else "N/A",
        "requirements": [r.text for r in f.control.requirements] if f.control else [],
        "document_name": f.document.filename if f.document else "N/A",
        "status": f.status,
        "severity": f.severity,
        "risk_score": f.risk_score,
        "confidence": f.confidence,
        "explanation": f.explanation,
        "missing_requirements": f.missing_requirements,
        "recommendation": f.recommendation,
        "reviewer_decision": f.reviewer_decision,
        "reviewer_comments": f.reviewer_comments,
        "evidence": evidence_list,
        "risk_assessment": risk_data,
        "remediation_tasks": tasks,
        "reviews": reviews,
        "created_at": f.created_at.isoformat(),
    }


# --- REMEDIATION ---
@router.get("/remediation")
def list_remediation_tasks(
    status: Optional[str] = None,
    priority: Optional[str] = None,
    assigned_to: Optional[str] = None,
    finding_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    query = db.query(RemediationTask)
    if status:
        query = query.filter(RemediationTask.status == status.upper())
    if priority:
        query = query.filter(RemediationTask.priority == priority.upper())
    if assigned_to:
        query = query.filter(RemediationTask.assigned_to.ilike(f"%{assigned_to}%"))
    if finding_id:
        query = query.filter(RemediationTask.finding_id == finding_id)

    tasks = query.order_by(desc(RemediationTask.created_at)).all()
    return [
        {
            "id": t.id,
            "finding_id": t.finding_id,
            "finding_title": t.finding.title if t.finding else "Finding",
            "control_id": t.finding.control.control_id if t.finding and t.finding.control else "N/A",
            "control_title": t.finding.control.title if t.finding and t.finding.control else (t.finding.title if t.finding else "N/A"),
            "framework_code": t.finding.control.framework.code if t.finding and t.finding.control and t.finding.control.framework else "N/A",
            "document_id": t.finding.document_id if t.finding else None,
            "document_filename": t.finding.document.filename if t.finding and t.finding.document else "N/A",
            "title": t.title,
            "problem_statement": t.problem_statement,
            "recommended_action": t.recommended_action,
            "implementation_steps": t.implementation_steps,
            "expected_outcome": t.expected_outcome,
            "priority": t.priority,
            "status": t.status,
            "assigned_to": t.assigned_to,
            "due_date": t.due_date.isoformat() if t.due_date else None,
            "evidence_count": len(t.finding.evidence_items) if t.finding and t.finding.evidence_items else 0,
            "created_at": t.created_at.isoformat(),
            "updated_at": t.updated_at.isoformat() if t.updated_at else t.created_at.isoformat(),
        }
        for t in tasks
    ]


@router.get("/remediation/{task_id}")
def get_remediation_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(RemediationTask).filter(RemediationTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail=f"Remediation task #{task_id} not found.")

    f = task.finding
    evidence_list = []
    if f and f.evidence_items:
        evidence_list = [
            {
                "id": ev.id,
                "page_number": ev.page_number,
                "section": ev.section,
                "snippet": ev.snippet,
                "confidence": ev.confidence,
            }
            for ev in f.evidence_items
        ]

    return {
        "id": task.id,
        "finding_id": task.finding_id,
        "finding": {
            "id": f.id if f else None,
            "title": f.title if f else "Finding",
            "control_id": f.control.control_id if f and f.control else "N/A",
            "control_title": f.control.title if f and f.control else "N/A",
            "framework_code": f.control.framework.code if f and f.control and f.control.framework else "N/A",
            "status": f.status if f else "N/A",
            "severity": f.severity if f else "MEDIUM",
            "risk_score": f.risk_score if f else 0,
            "missing_requirements": f.missing_requirements if f else None,
            "evidence": evidence_list,
        } if f else None,
        "title": task.title,
        "problem_statement": task.problem_statement,
        "recommended_action": task.recommended_action,
        "implementation_steps": task.implementation_steps,
        "expected_outcome": task.expected_outcome,
        "priority": task.priority,
        "status": task.status,
        "assigned_to": task.assigned_to,
        "due_date": task.due_date.isoformat() if task.due_date else None,
        "created_at": task.created_at.isoformat(),
        "updated_at": task.updated_at.isoformat() if task.updated_at else task.created_at.isoformat(),
    }


@router.post("/remediation/generate/{finding_id}", status_code=status.HTTP_201_CREATED)
def api_generate_finding_remediation(finding_id: int, data: Optional[dict] = None, db: Session = Depends(get_db)):
    """Generates or updates prescriptive remediation task for a specific finding."""
    try:
        task = create_remediation_task_for_finding(db, finding_id, overrides=data or {})
        return {
            "message": "Remediation task generated successfully.",
            "task_id": task.id,
            "finding_id": task.finding_id,
            "title": task.title,
            "priority": task.priority,
            "status": task.status,
            "assigned_to": task.assigned_to,
            "due_date": task.due_date.isoformat() if task.due_date else None,
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate remediation task: {str(e)}")


@router.post("/remediation/generate-all/{document_id}", status_code=status.HTTP_201_CREATED)
def api_batch_generate_document_remediations(document_id: int, db: Session = Depends(get_db)):
    """Batch generates remediation tasks for all unresolved findings of a document."""
    try:
        tasks = batch_generate_remediation_tasks(db, document_id)
        return {
            "document_id": document_id,
            "total_generated": len(tasks),
            "task_ids": [t.id for t in tasks],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch remediation generation failed: {str(e)}")


@router.post("/remediation", status_code=status.HTTP_201_CREATED)
def api_create_custom_remediation_task(data: dict, db: Session = Depends(get_db)):
    """Manually creates a remediation task for a finding."""
    finding_id = data.get("finding_id")
    if not finding_id:
        raise HTTPException(status_code=400, detail="finding_id is required.")

    finding = db.query(Finding).filter(Finding.id == finding_id).first()
    if not finding:
        raise HTTPException(status_code=404, detail=f"Finding #{finding_id} not found.")

    title = data.get("title") or f"Remediate: {finding.title}"
    problem = data.get("problem_statement") or finding.explanation or "Identified compliance gap requiring mitigation."
    rec_action = data.get("recommended_action") or "Implement operational procedures satisfying control requirements."
    steps = data.get("implementation_steps") or "1. Review requirements.\n2. Implement policy.\n3. Verify."
    expected_outcome = data.get("expected_outcome") or "Full compliance achieved."
    priority = (data.get("priority") or finding.severity or "MEDIUM").upper()
    task_status = (data.get("status") or "OPEN").upper()
    assigned_to = data.get("assigned_to") or "Compliance Operations Team"

    due_date_val = None
    if data.get("due_date"):
        try:
            from datetime import date as d_date
            due_date_val = d_date.fromisoformat(str(data["due_date"]))
        except Exception:
            pass

    task = RemediationTask(
        finding_id=finding.id,
        title=title,
        problem_statement=problem,
        recommended_action=rec_action,
        implementation_steps=steps,
        expected_outcome=expected_outcome,
        priority=priority,
        status=task_status,
        assigned_to=assigned_to,
        due_date=due_date_val,
    )
    db.add(task)
    db.add(AuditLog(
        entity_type="REMEDIATION_TASK",
        entity_id=str(task.id or "NEW"),
        action="CREATE_MANUAL",
        details=f"Custom remediation task '{title}' created for finding #{finding.id}.",
    ))
    db.commit()
    db.refresh(task)

    return {
        "id": task.id,
        "finding_id": task.finding_id,
        "title": task.title,
        "priority": task.priority,
        "status": task.status,
        "assigned_to": task.assigned_to,
        "due_date": task.due_date.isoformat() if task.due_date else None,
    }


@router.put("/remediation/{task_id}")
def api_update_remediation_task(task_id: int, data: dict, db: Session = Depends(get_db)):
    """Updates a remediation task's lifecycle status, assignee, due date, and content."""
    due_date_val = None
    if "due_date" in data and data["due_date"]:
        try:
            from datetime import date as d_date
            due_date_val = d_date.fromisoformat(str(data["due_date"]))
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid due_date format (expected YYYY-MM-DD): {str(e)}")

    try:
        task = update_remediation_task(
            db=db,
            task_id=task_id,
            status=data.get("status"),
            assigned_to=data.get("assigned_to"),
            due_date=due_date_val,
            title=data.get("title"),
            recommended_action=data.get("recommended_action"),
            implementation_steps=data.get("implementation_steps"),
        )
        if "priority" in data and data["priority"]:
            task.priority = data["priority"].upper()
            db.commit()
            db.refresh(task)

        return {
            "message": "Remediation task updated successfully.",
            "id": task.id,
            "status": task.status,
            "priority": task.priority,
            "assigned_to": task.assigned_to,
            "due_date": task.due_date.isoformat() if task.due_date else None,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Update failed: {str(e)}")


@router.delete("/remediation/{task_id}")
def api_delete_remediation_task(task_id: int, db: Session = Depends(get_db)):
    """Deletes a remediation task."""
    task = db.query(RemediationTask).filter(RemediationTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail=f"Remediation task #{task_id} not found.")

    db.add(AuditLog(
        entity_type="REMEDIATION_TASK",
        entity_id=str(task.id),
        action="DELETE",
        details=f"Remediation task #{task.id} ('{task.title}') was deleted.",
    ))
    db.delete(task)
    db.commit()
    return {"message": f"Remediation task #{task_id} deleted successfully."}


# --- REVIEW QUEUE ---
@router.get("/review-queue")
def list_review_queue(
    decision: Optional[str] = "PENDING",
    document_id: Optional[int] = None,
    framework_code: Optional[str] = None,
    db: Session = Depends(get_db)
):
    findings = get_review_queue_findings(db, decision=decision, document_id=document_id, framework_code=framework_code)
    return [
        {
            "id": f.id,
            "control_id": f.control.control_id if f.control else "N/A",
            "control_title": f.control.title if f.control else f.title,
            "framework_code": f.control.framework.code if f.control and f.control.framework else "N/A",
            "framework_name": f.control.framework.name if f.control and f.control.framework else "N/A",
            "document_id": f.document_id,
            "document_name": f.document.filename if f.document else "N/A",
            "title": f.title,
            "status": f.status,
            "severity": f.severity,
            "risk_score": f.risk_score,
            "confidence": f.confidence,
            "explanation": f.explanation,
            "missing_requirements": f.missing_requirements,
            "recommendation": f.recommendation,
            "evidence_count": len(f.evidence_items) if f.evidence_items else 0,
            "reviewer_decision": f.reviewer_decision,
            "reviewer_comments": f.reviewer_comments,
            "reviews_count": len(f.reviews) if f.reviews else 0,
            "created_at": f.created_at.isoformat(),
        }
        for f in findings
    ]


@router.post("/review-queue/{finding_id}", status_code=status.HTTP_200_OK)
def api_submit_finding_review(
    finding_id: int,
    data: dict,
    db: Session = Depends(get_db)
):
    """
    Submits a human attestation decision (APPROVE, REJECT, MODIFY, MARK_REVIEWED)
    for a compliance finding. Mandates comments for rejections/modifications,
    records an immutable Review entry, and adds an immutable AuditLog.
    """
    reviewer_id = None

    action = data.get("action")
    if not action:
        raise HTTPException(status_code=400, detail="Action is required (APPROVE, REJECT, MODIFY, MARK_REVIEWED).")

    comments = data.get("comments")
    status_override = data.get("status_override")
    severity_override = data.get("severity_override")
    risk_score_override = data.get("risk_score_override")
    if risk_score_override is not None:
        try:
            risk_score_override = int(risk_score_override)
        except Exception:
            raise HTTPException(status_code=400, detail="risk_score_override must be an integer.")

    try:
        finding, review, audit = process_finding_review(
            db=db,
            finding_id=finding_id,
            action=action,
            comments=comments,
            reviewer_id=reviewer_id,
            status_override=status_override,
            severity_override=severity_override,
            risk_score_override=risk_score_override,
        )
        return {
            "message": f"Attestation '{review.action}' recorded successfully.",
            "finding_id": finding.id,
            "review_id": review.id,
            "action": review.action,
            "decision": finding.reviewer_decision,
            "comments": review.comments,
            "status": finding.status,
            "severity": finding.severity,
            "risk_score": finding.risk_score,
            "reviewer_id": reviewer_id,
            "created_at": review.created_at.isoformat(),
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Review processing failed: {str(e)}")


@router.get("/findings/{finding_id}/reviews")
def api_get_finding_reviews(finding_id: int, db: Session = Depends(get_db)):
    """Retrieves full chronological review history and auditor comments for a finding."""
    f = db.query(Finding).filter(Finding.id == finding_id).first()
    if not f:
        raise HTTPException(status_code=404, detail=f"Finding #{finding_id} not found.")

    history = get_finding_review_history(db, finding_id)
    return {
        "finding_id": finding_id,
        "current_decision": f.reviewer_decision,
        "current_status": f.status,
        "current_severity": f.severity,
        "reviews_count": len(history),
        "history": history,
    }


# --- AUDIT TRAIL ---
@router.get("/audit-trail")
def list_audit_logs(
    entity_type: Optional[str] = None,
    action: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    query = db.query(AuditLog)
    if entity_type:
        query = query.filter(AuditLog.entity_type == entity_type.upper())
    if action:
        query = query.filter(AuditLog.action.ilike(f"%{action}%"))
    if search:
        s = f"%{search}%"
        query = query.filter(
            (AuditLog.details.ilike(s)) |
            (AuditLog.action.ilike(s)) |
            (AuditLog.entity_type.ilike(s)) |
            (AuditLog.entity_id.ilike(s))
        )

    logs = query.order_by(desc(AuditLog.created_at)).offset(offset).limit(limit).all()
    return [
        {
            "id": l.id,
            "user_name": "Compliance Officer" if l.action.startswith("REVIEW_") or l.action in ("UPLOAD", "GENERATE_REPORT") else "System Process",
            "user_role": "compliance_officer" if l.action.startswith("REVIEW_") or l.action in ("UPLOAD", "GENERATE_REPORT") else "automated_engine",
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "action": l.action,
            "details": l.details,
            "ip_address": l.ip_address,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]


# --- REPORTS & PDF ATTESTATION ENGINE ---
@router.post("/reports/generate", status_code=status.HTTP_201_CREATED)
def generate_report(data: dict, db: Session = Depends(get_db)):
    """
    Generate a professional audit-grade compliance PDF report from real database data.
    Synthesizes: Document -> Evidence -> Control -> Finding -> Risk -> Remediation -> Review -> Report.
    """
    document_id = data.get("document_id")
    framework_code = data.get("framework_code")
    framework_id = data.get("framework_id")
    custom_title = data.get("title")

    # Resolve framework if framework_id was passed
    target_framework = None
    if framework_id:
        target_framework = db.query(Framework).filter(Framework.id == framework_id).first()
        if target_framework:
            framework_code = target_framework.code
    elif framework_code:
        target_framework = db.query(Framework).filter(Framework.code == framework_code).first()

    # Resolve document if document_id was passed
    target_document = None
    if document_id:
        target_document = db.query(Document).filter(Document.id == document_id).first()
        if not target_document:
            raise HTTPException(status_code=404, detail=f"Document with ID {document_id} not found.")

    # Generate unique output file path
    unique_report_id = uuid.uuid4().hex[:12]
    filename = f"veridexa_compliance_report_{unique_report_id}.pdf"
    output_path = os.path.join(STORAGE_REPORTS_DIR, filename)

    try:
        meta = generate_compliance_pdf(
            db=db,
            output_path=output_path,
            document_id=document_id,
            framework_code=framework_code,
            title=custom_title,
        )
    except Exception as e:
        if os.path.exists(output_path):
            os.remove(output_path)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to compile PDF compliance report: {str(e)}"
        )

    # Persist report entity
    summary_text = (
        f"Executive compliance attestation synthesized across {meta['evaluated_count']} evaluated controls. "
        f"Verified compliance score: {meta['overall_score']}%, Average Risk: {meta['avg_risk']}/100, "
        f"Peak Risk: {meta['max_risk']}, Pass: {meta['pass_count']}, Partial: {meta['partial_count']}, "
        f"Fail: {meta['fail_count']}, Insufficient Evidence: {meta['insufficient_count']}."
    )

    # Persist report to Vercel Blob if enabled
    persisted_report_path = output_path
    if is_blob_enabled():
        try:
            with open(output_path, "rb") as rf:
                persisted_report_path = upload_blob(
                    f"reports/{filename}",
                    rf.read(),
                    content_type="application/pdf",
                )
            if os.path.exists(output_path):
                os.remove(output_path)
        except Exception as e:
            print(f"Warning: Vercel Blob report upload failed, keeping local path: {e}")

    db_report = Report(
        title=meta["title"],
        framework_id=target_framework.id if target_framework else None,
        document_id=target_document.id if target_document else None,
        report_type="EXECUTIVE_AUDIT",
        status="COMPLETED",
        file_path=persisted_report_path,
        summary=summary_text,
        compliance_score=meta["overall_score"],
    )
    db.add(db_report)
    db.commit()
    db.refresh(db_report)

    # Immutable Audit Log
    db.add(AuditLog(
        user_id=None,
        entity_type="REPORT",
        entity_id=str(db_report.id),
        action="GENERATE_REPORT",
        details=f"Generated PDF audit report '{db_report.title}' ({meta['overall_score']}% score, {meta['file_size']} bytes, SHA: {meta['report_hash']}).",
    ))
    db.commit()

    return {
        "id": db_report.id,
        "title": db_report.title,
        "framework_name": target_framework.name if target_framework else "All Active Frameworks",
        "document_name": target_document.filename if target_document else "Entire Corpus",
        "status": db_report.status,
        "compliance_score": db_report.compliance_score,
        "file_path": db_report.file_path,
        "file_size": meta["file_size"],
        "summary": db_report.summary,
        "report_hash": meta["report_hash"],
        "created_at": db_report.created_at.isoformat(),
    }


@router.get("/reports")
def list_reports(db: Session = Depends(get_db)):
    reports = db.query(Report).order_by(desc(Report.created_at)).all()
    results = []
    for r in reports:
        file_sz = os.path.getsize(r.file_path) if r.file_path and os.path.exists(r.file_path) else 0
        doc_name = r.document.filename if r.document else "Entire Corpus"
        results.append({
            "id": r.id,
            "title": r.title,
            "framework_name": r.framework.name if r.framework else "All Frameworks",
            "document_name": doc_name,
            "status": r.status,
            "compliance_score": r.compliance_score,
            "file_path": r.file_path,
            "file_size": file_sz,
            "summary": r.summary,
            "created_at": r.created_at.isoformat(),
        })
    return results


@router.get("/reports/{report_id}")
def get_report_detail(report_id: int, db: Session = Depends(get_db)):
    r = db.query(Report).filter(Report.id == report_id).first()
    if not r:
        raise HTTPException(status_code=404, detail=f"Report with ID {report_id} not found.")

    file_sz = os.path.getsize(r.file_path) if r.file_path and os.path.exists(r.file_path) else 0
    return {
        "id": r.id,
        "title": r.title,
        "framework_name": r.framework.name if r.framework else "All Frameworks",
        "document_name": r.document.filename if r.document else "Entire Corpus",
        "status": r.status,
        "compliance_score": r.compliance_score,
        "file_path": r.file_path,
        "file_size": file_sz,
        "summary": r.summary,
        "created_at": r.created_at.isoformat(),
    }


@router.get("/reports/{report_id}/download")
def download_report(report_id: int, db: Session = Depends(get_db)):
    r = db.query(Report).filter(Report.id == report_id).first()
    if not r:
        raise HTTPException(status_code=404, detail=f"Report with ID {report_id} not found.")

    clean_name = sanitize_filename(r.title)
    if not clean_name.lower().endswith(".pdf"):
        clean_name += ".pdf"

    if r.file_path and r.file_path.startswith("http"):
        try:
            pdf_bytes = download_blob(r.file_path)
            return Response(
                content=pdf_bytes,
                media_type="application/pdf",
                headers={"Content-Disposition": f'attachment; filename="{clean_name}"'},
            )
        except Exception as e:
            raise HTTPException(status_code=404, detail=f"Failed to retrieve PDF report from storage: {e}")

    if not r.file_path or not os.path.exists(r.file_path):
        raise HTTPException(status_code=404, detail="PDF report binary file not found on server.")

    return FileResponse(
        path=r.file_path,
        media_type="application/pdf",
        filename=clean_name,
    )


@router.delete("/reports/{report_id}")
def delete_report(report_id: int, db: Session = Depends(get_db)):
    r = db.query(Report).filter(Report.id == report_id).first()
    if not r:
        raise HTTPException(status_code=404, detail=f"Report with ID {report_id} not found.")

    if r.file_path and r.file_path.startswith("http"):
        delete_blob(r.file_path)
    elif r.file_path and os.path.exists(r.file_path):
        try:
            os.remove(r.file_path)
        except Exception:
            pass

    db.delete(r)
    db.commit()
    return {"message": f"Report {report_id} successfully deleted."}


# --- RAG & SEMANTIC RETRIEVAL ---
@router.post("/rag/search")
def rag_search(data: dict, db: Session = Depends(get_db)):
    query = data.get("query")
    if not query or not query.strip():
        raise HTTPException(status_code=400, detail="Search query is required.")

    document_id = data.get("document_id")
    top_k = int(data.get("top_k", 5))
    min_score = float(data.get("min_score", 0.20))

    results = semantic_search(
        db=db,
        query=query,
        document_id=int(document_id) if document_id else None,
        top_k=top_k,
        min_score=min_score,
    )
    return {
        "query": query,
        "document_id": document_id,
        "results_count": len(results),
        "results": results,
    }


@router.post("/rag/match-controls")
def rag_match_controls(data: dict, db: Session = Depends(get_db)):
    document_id = data.get("document_id")
    if not document_id:
        raise HTTPException(status_code=400, detail="document_id is required.")

    framework_code = data.get("framework_code")
    try:
        results = match_controls_to_document(
            db=db,
            document_id=int(document_id),
            framework_code=framework_code if framework_code and framework_code != "ALL" else None,
        )
        return results
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"RAG matching failed: {str(e)}")


@router.post("/rag/embed-all")
def rag_embed_all(db: Session = Depends(get_db)):
    count = embed_all_unembedded_chunks(db)
    return {"message": f"Successfully processed embeddings for {count} chunks.", "embedded_count": count}


# --- AI COMPLIANCE ANALYZER ---
@router.post("/analysis/run")
def run_compliance_analysis(data: dict, db: Session = Depends(get_db)):
    document_id = data.get("document_id")
    if not document_id:
        raise HTTPException(status_code=400, detail="document_id is required.")

    framework_code = data.get("framework_code")
    try:
        report = analyze_document_compliance(
            db=db,
            document_id=int(document_id),
            framework_code=framework_code if framework_code and framework_code != "ALL" else None,
        )
        return report
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Compliance analysis failed: {str(e)}")


@router.post("/analysis/stream")
def stream_compliance_analysis(data: dict, db: Session = Depends(get_db)):
    """Stream real-time SSE compliance analysis progress events per control."""
    document_id = data.get("document_id")
    if not document_id:
        raise HTTPException(status_code=400, detail="document_id is required.")

    framework_code = data.get("framework_code")
    fw = framework_code if framework_code and framework_code != "ALL" else None

    def event_generator():
        try:
            for event in analyze_document_compliance_stream(
                db=db,
                document_id=int(document_id),
                framework_code=fw,
            ):
                yield f"data: {json.dumps(event)}\n\n"
        except ValueError as e:
            yield f"data: {json.dumps({'event': 'error', 'status_code': 404, 'message': str(e)})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'event': 'error', 'status_code': 500, 'message': f'Compliance analysis failed: {str(e)}'})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/analysis/results/{document_id}")
def get_analysis_results(document_id: int, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    findings = db.query(Finding).filter(Finding.document_id == document_id).all()
    results = []
    counts = {"PASS": 0, "PARTIAL": 0, "FAIL": 0, "NOT_APPLICABLE": 0, "INSUFFICIENT_EVIDENCE": 0}

    for f in findings:
        counts[f.status] = counts.get(f.status, 0) + 1
        results.append({
            "id": f.id,
            "control_id": f.control.control_id if f.control else "N/A",
            "control_title": f.control.title if f.control else f.title,
            "category": f.control.category if f.control else "General",
            "status": f.status,
            "severity": f.severity,
            "risk_score": f.risk_score,
            "confidence": f.confidence,
            "explanation": f.explanation,
            "missing_requirements": [r.strip() for r in f.missing_requirements.split(";")] if f.missing_requirements else [],
            "recommendation": f.recommendation,
            "evidence": [
                {
                    "page_number": e.page_number,
                    "section": e.section,
                    "snippet": e.snippet,
                    "confidence": e.confidence,
                }
                for e in f.evidence_items
            ],
            "reviewer_decision": f.reviewer_decision,
            "created_at": f.created_at.isoformat(),
        })

    return {
        "document_id": doc.id,
        "document_name": doc.filename,
        "total_findings": len(findings),
        "summary_counts": counts,
        "findings": results,
    }


# --- DETERMINISTIC RISK ENGINE ---
@router.post("/risk/calculate")
def api_calculate_risk(data: dict):
    """
    Pure deterministic risk calculation endpoint (independent from LLM).
    Takes likelihood (1-5), impact (1-5), control_gap (0-1), confidence (0-1).
    """
    likelihood = int(data.get("likelihood", 3))
    impact = int(data.get("impact", 3))
    control_gap = float(data.get("control_gap", 0.5))
    confidence = float(data.get("confidence", 0.8))

    score, classification, rationale = calculate_risk_score(
        likelihood=likelihood,
        impact=impact,
        control_gap=control_gap,
        confidence=confidence,
    )
    return {
        "likelihood": likelihood,
        "impact": impact,
        "control_gap": control_gap,
        "confidence": confidence,
        "calculated_score": score,
        "classification": classification,
        "rationale": rationale,
    }


@router.post("/risk/assess-finding/{finding_id}")
def api_assess_finding_risk(finding_id: int, data: Optional[dict] = None, db: Session = Depends(get_db)):
    """Recalculate or override deterministic risk for a specific finding."""
    try:
        risk_rec = assess_finding_risk(db, finding_id, overrides=data or {})
        return {
            "finding_id": finding_id,
            "likelihood": risk_rec.likelihood,
            "impact": risk_rec.impact,
            "control_gap": risk_rec.control_gap,
            "confidence": risk_rec.confidence,
            "calculated_score": risk_rec.calculated_score,
            "classification": risk_rec.classification,
            "rationale": risk_rec.rationale,
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Risk assessment failed: {str(e)}")


@router.post("/risk/assess-document/{document_id}")
def api_batch_assess_document(document_id: int, db: Session = Depends(get_db)):
    """Batch recalculates deterministic risk for all findings of a document."""
    try:
        results = batch_assess_document_findings(db, document_id)
        return {
            "document_id": document_id,
            "total_assessed": len(results),
            "assessments": results,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch risk assessment failed: {str(e)}")


@router.get("/risk/config")
def api_get_risk_config():
    """Retrieve active risk engine parameters and cutoffs."""
    cfg = get_active_risk_config()
    return cfg.model_dump()


@router.post("/risk/config")
def api_update_risk_config(data: dict):
    """Update active risk engine parameters and cutoffs."""
    try:
        cfg = update_active_risk_config(data)
        return {"message": "Risk engine configuration updated successfully.", "config": cfg.model_dump()}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid risk configuration: {str(e)}")


@router.get("/ai/config")
def api_get_ai_config():
    """Retrieve active AI provider status and model configuration (keys masked)."""
    return get_ai_status()


@router.post("/ai/config")
def api_update_ai_config(data: dict):
    """Update runtime AI provider and model selection."""
    try:
        status_data = update_ai_config(data)
        return {"message": "AI provider configuration updated successfully.", "config": status_data}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid AI configuration: {str(e)}")



