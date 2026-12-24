import json
import math
import re
from typing import List, Dict, Any, Optional, Tuple
import numpy as np
from sqlalchemy.orm import Session

from app.models.document import Document, DocumentChunk
from app.models.compliance import Framework, Control, Requirement
from app.services.ai_provider import (
    generate_embedding,
    generate_embeddings_batch,
    resolve_provider,
)

# Dimension for dense embedding representation (standard SentenceTransformer/MiniLM size)
EMBEDDING_DIM = 384

# Compliance Domain Vocabulary Clusters for Dense Semantic Projection
COMPLIANCE_DOMAIN_CLUSTERS = {
    #0 Identity & Access Management (Dims 0-47)
    0: [
        "mfa", "multi-factor", "authentication", "password", "credential", "rbac",
        "access control", "least privilege", "privilege", "authorization", "single sign-on",
        "sso", "identity", "biometric", "authenticator", "session", "user access", "pam"
    ],
    # 1 Data Protection & Cryptography (Dims 48-95)
    1: [
        "encryption", "aes-256", "tls", "cryptographic", "at-rest", "in-transit",
        "cipher", "key management", "kms", "pseudonymization", "masking", "tokenization",
        "hashing", "ssl", "data classification", "sensitive data", "confidential"
    ],
    # 2 Incident Management & Breach Response (Dims 96-143)
    2: [
        "incident", "breach", "cert-in", "72 hours", "containment", "forensics",
        "escalation", "triage", "post-mortem", "root cause", "compromise", "spill",
        "notification", "security incident", "response team", "csirt", "soc", "alert"
    ],
    # 3 Governance, Legal & Enterprise Policy (Dims 144-191)
    3: [
        "governance", "policy", "charter", "leadership", "executive", "board",
        "compliance", "regulatory", "standard", "guideline", "legal", "oversight",
        "roles and responsibilities", "acceptable use", "code of conduct", "audit committee"
    ],
    # 4 Third-Party & Supply Chain Risk (Dims 192-239)
    4: [
        "vendor", "third-party", "supplier", "supply chain", "contractor", "partner",
        "sla", "due diligence", "subprocessor", "fourth-party", "external provider",
        "vendor assessment", "vendor risk", "procurement", "msa"
    ],
    # 5 Privacy, Consent & Data Principal Rights (Dims 240-287)
    5: [
        "consent", "notice", "withdrawal", "data principal", "data fiduciary", "dpo",
        "data protection officer", "grievance", "erasure", "deletion", "rectification",
        "child", "parental consent", "dpdp", "purpose limitation", "retention period",
        "personal data", "right to access", "data subject"
    ],
    # 6 Asset Management & Continuous Monitoring (Dims 288-335)
    6: [
        "asset", "inventory", "discovery", "monitoring", "siem", "logging", "audit log",
        "telemetry", "vulnerability", "patching", "scanner", "endpoint", "cve",
        "detection", "configuration", "baseline", "cmdb"
    ],
    # 7 Resilience, Backup & Business Continuity (Dims 336-383)
    7: [
        "resilience", "backup", "recovery", "rto", "rpo", "disaster recovery", "bcp",
        "failover", "redundancy", "continuity", "restoration", "dr drill", "offsite",
        "immutable backup", "air-gapped"
    ],
}


class ComplianceEmbeddingEngine:
    '''
    Generates deterministic, unit-normalized 384-dimensional dense vectors with
    domain-grounded regulatory semantic projection.
    
    Compatible with:
    - PostgreSQL pgvector extension (via '<=>' cosine distance or inner product)
    - In-memory NumPy vector operations (exact cosine similarity dot product)
    '''

    def __init__(self, dim: int = EMBEDDING_DIM):
        self.dim = dim
        self.cluster_size = dim // len(COMPLIANCE_DOMAIN_CLUSTERS)

    def _tokenize(self, text: str) -> List[str]:
        clean = text.lower()
        tokens = re.findall(r'[a-z0-9]+(-[a-f0-9]+)', clean)
        if not tokens:
            tokens = re.findall(r'[a-z0-9]+', clean)
        return tokens

    def _hash_to_dim(self, term: str, start_dim: int, end_dim: int) -> int:
        h = 5381
        for char in term:
            h = ((h << 5) + h) + ord(char)
        span = end_dim - start_dim
        return start_dim + (abs(h) % span)

    def embed_text(self, text: str) -> List[float]:
        """
        Produce a normalized 384-dimensional dense embedding vector for any text.
        Vector norm is strictly 1.0 (unit vector).
        """
        if not text or not text.strip():
            return [0.0] * self.dim

        vector = np.zeros(self.dim, dtype=np.float32)
        tokens = self._tokenize(text)
        if not tokens:
            return [0.0] * self.dim

        unigrams = tokens
        bigrams = [f"{tokens[i]} {tokens[i+1]}" for i in range(len(tokens) - 1)]
        all_terms = unigrams + bigrams

        for term in all_terms:
            dim_idx = self._hash_to_dim(term, 0, self.dim)
            weight = 1.0 if " " not in term else 1.5
            vector[dim_idx] += weight

        for cluster_id, keywords in COMPLIANCE_DOMAIN_CLUSTERS.items():
            start_dim = cluster_id * self.cluster_size
            end_dim = start_dim + self.cluster_size

            for kw in keywords:
                if kw in text.lower():
                    boost_dim = self._hash_to_dim(kw, start_dim, end_dim)
                    vector[boost_dim] += 4.5
                    vector[(boost_dim + 1) % self.dim] += 2.0
                    vector[(boost_dim - 1) % self.dim] += 2.0


        norm = np.linalg.norm(vector)
        if norm > 0:
            vector = vector / norm


        return [round(float(x), 6) for x in vector]

    def cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        u = np.array(vec1, dtype=np.float32)
        v = np.array(vec2, dtype=np.float32)
        dot = float(np.dot(u, v))
        return max(0.0, min(1.0, dot))


embedding_engine = ComplianceEmbeddingEngine()



def _embed_texts_with_active_provider(texts: List[str]) -> Tuple[List[List[float]], str]:
    """Generate embeddings via configured cloud provider, falling back to local deterministic vectors."""
    cloud_vecs, provider = generate_embeddings_batch(texts)
    if cloud_vecs is not None and len(cloud_vecs) == len(texts):
        return cloud_vecs, provider
    return [embedding_engine.embed_text(t) for t in texts], "local"


def embed_document_chunks(db: Session, document_id: int) -> int:
    chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == document_id).all()
    if not chunks:
        return 0

    batch_size = 32
    count = 0
    for start in range(0, len(chunks), batch_size):
        batch = chunks[start : start + batch_size]
        texts = [f"Section: {c.section_title or 'General'}\n{c.content}" for c in batch]
        vectors, _ = _embed_texts_with_active_provider(texts)
        for chunk, vec in zip(batch, vectors):
            chunk.embedding_json = json.dumps(vec)
            count += 1

    db.commit()
    return count


def embed_all_unembedded_chunks(db: Session) -> int:
    chunks = db.query(DocumentChunk).filter(
        (DocumentChunk.embedding_json.is_(None)) | (DocumentChunk.embedding_json == '')
    ).all()
    if not chunks:
        return 0

    batch_size = 32
    count = 0
    for start in range(0, len(chunks), batch_size):
        batch = chunks[start : start + batch_size]
        texts = [f"Section: {c.section_title or 'General'}\n{c.content}" for c in batch]
        vectors, _ = _embed_texts_with_active_provider(texts)
        for chunk, vec in zip(batch, vectors):
            chunk.embedding_json = json.dumps(vec)
            count += 1

    if count > 0:
        db.commit()
    return count


def semantic_search(
    db: Session,
    query: str,
    document_id: Optional[int] = None,
    top_k: int = 5,
    min_score: float = 0.30,
) -> List[Dict[str, Any]]:
    cloud_query_vec, _ = generate_embedding(query)
    raw_query_vec = cloud_query_vec if cloud_query_vec is not None else embedding_engine.embed_text(query)
    query_vec = np.array(raw_query_vec, dtype=np.float32)
    if np.linalg.norm(query_vec) == 0:
        return []

    chunk_query = db.query(DocumentChunk)
    if document_id:
        chunk_query = chunk_query.filter(DocumentChunk.document_id == document_id)

    chunks = chunk_query.all()
    if not chunks:
        return []

    results = []
    dirty = False
    for chunk in chunks:
        if not chunk.embedding_json:
            chunk_text = f"Section: {chunk.section_title or 'General'}\n{chunk.content}"
            cloud_vec, _ = generate_embedding(chunk_text)
            vec = cloud_vec if cloud_vec is not None else embedding_engine.embed_text(chunk_text)
            chunk.embedding_json = json.dumps(vec)
            dirty = True
        else:
            vec = json.loads(chunk.embedding_json)

        vec_np = np.array(vec, dtype=np.float32)
        if vec_np.shape != query_vec.shape:
            continue
        sim = float(np.dot(query_vec, vec_np))
        sim = max(0.0, min(1.0, sim))

        if sim >= min_score:
            results.append({
                "chunk_id": chunk.id,
                "document_id": chunk.document_id,
                "document_name": chunk.document.filename if chunk.document else "Unknown",
                "chunk_index": chunk.chunk_index,
                "page_number": chunk.page_number,
                "section_title": chunk.section_title or "General Section",
                "content": chunk.content,
                "snippet": chunk.content[:300] + ("..." if len(chunk.content) > 300 else ""),
                "similarity_score": round(sim, 4),
                "token_count": chunk.token_count,
            })

    if dirty:
        db.commit()

    results.sort(key=lambda x: x["similarity_score"], reverse=True)
    return results[:top_k]


def match_controls_to_document(
    db: Session,
    document_id: int,
    framework_code: Optional[str] = None,
    strong_threshold: float = 0.50,
    partial_threshold: float = 0.30,
) -> Dict[str, Any]:
    """
    Connects compliance controls to document evidence through RAG retrieval.
    
    Enforces deterministic compliance grounding:
    - STRONG EVIDENCE: High semantic similarity (>= 0.50), clear page & section citation.
    - PARTIAL EVIDENCE: Moderate semantic similarity (0.30 <= s < 0.50).
    - INSUFFICIENT EVIDENCE: Low semantic similarity (< 0.30).
      Tagged as INSUFFICIENT EVIDENCE - never hallucinate evidence!
    """
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise ValueError(f"Document with ID {document_id} not found.")

    embed_document_chunks(db, document_id)

    control_query = db.query(Control)
    if framework_code:
        control_query = control_query.join(Framework).filter(Framework.code == framework_code)

    controls = control_query.all()
    if not controls:
        return {
            "document_id": doc.id,
            "document_name": doc.filename,
            "framework_code": framework_code or "ALL",
            "total_controls": 0,
            "matched_controls": 0,
            "insufficient_controls": 0,
            "coverage_percentage": 0,
            "controls": [],
        }

    matched_count = 0
    insufficient_count = 0
    control_matches = []

    for ctrl in controls:
        req_texts = " ".join(r.text for r in ctrl.requirements)
        search_query = f"{ctrl.title}. {ctrl.description}. {ctrl.guidance or ''} {req_texts}"

        retrieved_chunks = semantic_search(
            db=db,
            query=search_query,
            document_id=document_id,
            top_k=3,
            min_score=0.15,
        )

        best_chunk = retrieved_chunks[0] if retrieved_chunks else None
        best_score = best_chunk["similarity_score"] if best_chunk else 0.0

        if best_score >= strong_threshold:
            evidence_status = "STRONG EVIDENCE"
            matched_count += 1
            status_badge_class = "emerald"
        elif best_score >= partial_threshold:
            evidence_status = "PARTIAL EVIDENCE"
            matched_count += 1
            status_badge_class = "amber"
        else:
            evidence_status = "INSUFFICIENT EVIDENCE"
            insufficient_count += 1
            status_badge_class = "rose"

        control_matches.append({
            "control_id": ctrl.control_id,
            "title": ctrl.title,
            "category": ctrl.category,
            "framework_code": ctrl.framework.code if ctrl.framework else "N/A",
            "framework_name": ctrl.framework.name if ctrl.framework else "N/A",
            "description": ctrl.description,
            "requirements": [r.text for r in ctrl.requirements],
            "evidence_status": evidence_status,
            "status_badge_class": status_badge_class,
            "best_score": round(best_score, 4),
            "matched_chunk": best_chunk if best_score >= partial_threshold else None,
            "all_retrieved_chunks": retrieved_chunks[:2] if best_score >= partial_threshold else [],
        })

    return {
        "document_id": doc.id,
        "document_name": doc.filename,
        "framework_code": framework_code or "ALL",
        "total_controls": len(controls),
        "matched_controls": matched_count,
        "insufficient_controls": insufficient_count,
        "coverage_percentage": round((matched_count / len(controls)) * 100, 1) if controls else 0,
        "controls": control_matches,
    }