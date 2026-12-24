import os
import re
import hashlib
from typing import List, Optional, Tuple
from dataclasses import dataclass
from fastapi import HTTPException, status

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB


@dataclass
class ParsedChunk:
    chunk_index: int
    page_number: Optional[int]
    section_title: Optional[str]
    content: str
    token_count: int


@dataclass
class ParsedDocument:
    filename: str
    file_type: str
    file_size: int
    page_count: int
    sha256_hash: str
    chunks: List[ParsedChunk]


def sanitize_filename(filename: str) -> str:
    """Sanitize filename to prevent path traversal and shell injection."""
    clean_name = os.path.basename(filename)
    clean_name = re.sub(r'[^a-zA-Z0-9_.-]', '_', clean_name)
    if not clean_name:
        clean_name = "unnamed_document.txt"
    return clean_name


def validate_file_metadata(filename: str, file_size: int) -> str:
    """Validate file extension and size limits."""
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{ext}'. Allowed formats: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of 50 MB (Received: {file_size / (1024 * 1024):.1f} MB)"
        )
    return ext.replace(".", "")


def compute_sha256(file_path: str) -> str:
    """Compute cryptographic SHA-256 hash of a file."""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()


def estimate_tokens(text: str) -> int:
    """Estimate token count based on whitespace word boundaries (~1.3 tokens/word)."""
    words = len(text.split())
    return max(1, int(words * 1.3))


def _flush_pdf_section(
    chunks: List[ParsedChunk],
    chunk_idx: int,
    page_num: int,
    section_title: str,
    segments: List[str],
) -> int:
    """Emit one or more size-bounded ParsedChunks for a single PDF section."""
    if not segments:
        return chunk_idx

    full_text = "\n\n".join(segments)
    if len(full_text) <= 1800:
        chunks.append(ParsedChunk(
            chunk_index=chunk_idx,
            page_number=page_num,
            section_title=section_title,
            content=full_text,
            token_count=estimate_tokens(full_text),
        ))
        return chunk_idx + 1

    current_sub_chunk: List[str] = []
    current_len = 0
    for para in segments:
        current_sub_chunk.append(para)
        current_len += len(para)
        if current_len >= 1400:
            chunk_content = "\n\n".join(current_sub_chunk)
            chunks.append(ParsedChunk(
                chunk_index=chunk_idx,
                page_number=page_num,
                section_title=section_title,
                content=chunk_content,
                token_count=estimate_tokens(chunk_content),
            ))
            chunk_idx += 1
            current_sub_chunk = []
            current_len = 0

    if current_sub_chunk:
        chunk_content = "\n\n".join(current_sub_chunk)
        chunks.append(ParsedChunk(
            chunk_index=chunk_idx,
            page_number=page_num,
            section_title=section_title,
            content=chunk_content,
            token_count=estimate_tokens(chunk_content),
        ))
        chunk_idx += 1

    return chunk_idx


def parse_pdf(file_path: str) -> Tuple[int, List[ParsedChunk]]:
    """Parse PDF using PyMuPDF, extracting section-scoped chunks with exact page numbers."""
    import pymupdf as fitz

    doc = fitz.open(file_path)
    page_count = len(doc)
    chunks: List[ParsedChunk] = []
    chunk_idx = 1
    current_section = "General Overview"

    heading_pattern = re.compile(
        r'^(section|article|policy|chapter)\s+[\dA-Z]|^\d+(?:\.\d+)*[\.\:\)]\s+\S|^[A-Z0-9\s,&:-]{5,}$',
        re.IGNORECASE,
    )

    for page_num in range(1, page_count + 1):
        page = doc.load_page(page_num - 1)
        blocks = page.get_text("blocks")  # (x0, y0, x1, y1, text, block_no, block_type)

        section_segments: List[str] = []
        has_body_in_section = False

        for block in blocks:
            if block[6] == 0:  # Text block
                block_text = block[4].strip()
                if not block_text:
                    continue

                normalized_heading = block_text.replace('\n', ' ').strip()
                is_heading = (
                    len(block_text.splitlines()) <= 2
                    and 3 < len(normalized_heading) < 110
                    and not normalized_heading.endswith('.')
                    and bool(heading_pattern.match(normalized_heading))
                )

                if is_heading:
                    if has_body_in_section and section_segments:
                        chunk_idx = _flush_pdf_section(
                            chunks, chunk_idx, page_num, current_section, section_segments
                        )
                        section_segments = []
                        has_body_in_section = False
                    current_section = normalized_heading
                    section_segments.append(normalized_heading)
                else:
                    section_segments.append(block_text)
                    has_body_in_section = True

        if section_segments:
            chunk_idx = _flush_pdf_section(
                chunks, chunk_idx, page_num, current_section, section_segments
            )

    doc.close()
    return page_count, chunks


def parse_docx(file_path: str) -> Tuple[int, List[ParsedChunk]]:
    """Parse Word document using python-docx, detecting headings and estimating page boundaries."""
    from docx import Document as DocxDocument

    doc = DocxDocument(file_path)
    chunks: List[ParsedChunk] = []
    chunk_idx = 1
    current_section = "General Section"
    current_page = 1
    words_on_page = 0
    words_per_page = 350

    current_chunk_text = []

    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue

        # Check for Heading style
        style_name = para.style.name.lower() if para.style else ""
        if "heading" in style_name or re.match(r'^(section|policy|chapter|\d+\.)', text, re.IGNORECASE):
            if current_chunk_text:
                chunk_content = "\n\n".join(current_chunk_text)
                chunks.append(ParsedChunk(
                    chunk_index=chunk_idx,
                    page_number=current_page,
                    section_title=current_section,
                    content=chunk_content,
                    token_count=estimate_tokens(chunk_content),
                ))
                chunk_idx += 1
                current_chunk_text = []

            current_section = text
            continue

        current_chunk_text.append(text)
        word_count = len(text.split())
        words_on_page += word_count

        if words_on_page >= words_per_page:
            current_page += 1
            words_on_page = 0

        # Chunk threshold ~1500 chars
        if sum(len(p) for p in current_chunk_text) >= 1500:
            chunk_content = "\n\n".join(current_chunk_text)
            chunks.append(ParsedChunk(
                chunk_index=chunk_idx,
                page_number=current_page,
                section_title=current_section,
                content=chunk_content,
                token_count=estimate_tokens(chunk_content),
            ))
            chunk_idx += 1
            current_chunk_text = []

    # Check tables in DOCX
    for table in doc.tables:
        table_rows = []
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                table_rows.append(row_text)
        if table_rows:
            table_content = "[TABLE EVIDENCE]\n" + "\n".join(table_rows)
            chunks.append(ParsedChunk(
                chunk_index=chunk_idx,
                page_number=current_page,
                section_title=f"{current_section} (Table Data)",
                content=table_content,
                token_count=estimate_tokens(table_content),
            ))
            chunk_idx += 1

    if current_chunk_text:
        chunk_content = "\n\n".join(current_chunk_text)
        chunks.append(ParsedChunk(
            chunk_index=chunk_idx,
            page_number=current_page,
            section_title=current_section,
            content=chunk_content,
            token_count=estimate_tokens(chunk_content),
        ))

    return max(1, current_page), chunks


def parse_txt(file_path: str) -> Tuple[int, List[ParsedChunk]]:
    """Parse Plain Text document, detecting sections and chunking logically."""
    content = ""
    for encoding in ["utf-8", "utf-8-sig", "latin-1"]:
        try:
            with open(file_path, "r", encoding=encoding) as f:
                content = f.read()
            break
        except UnicodeDecodeError:
            continue

    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to decode text file. Ensure file is UTF-8 or standard ASCII encoded."
        )

    paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]
    chunks: List[ParsedChunk] = []
    chunk_idx = 1
    current_section = "Policy Content"
    current_page = 1
    words_on_page = 0
    words_per_page = 400

    current_chunk_text = []

    for para in paragraphs:
        # Check if line looks like a header
        lines = para.splitlines()
        first_line = lines[0].strip()
        if (len(lines) == 1 or len(first_line) < 80) and re.match(r'^(section|policy|#|\d+\.|\b[A-Z\s]{4,}\b)', first_line, re.IGNORECASE):
            if current_chunk_text:
                chunk_content = "\n\n".join(current_chunk_text)
                chunks.append(ParsedChunk(
                    chunk_index=chunk_idx,
                    page_number=current_page,
                    section_title=current_section,
                    content=chunk_content,
                    token_count=estimate_tokens(chunk_content),
                ))
                chunk_idx += 1
                current_chunk_text = []
            current_section = first_line.lstrip("#").strip()

        current_chunk_text.append(para)
        word_count = len(para.split())
        words_on_page += word_count

        if words_on_page >= words_per_page:
            current_page += 1
            words_on_page = 0

        if sum(len(p) for p in current_chunk_text) >= 1500:
            chunk_content = "\n\n".join(current_chunk_text)
            chunks.append(ParsedChunk(
                chunk_index=chunk_idx,
                page_number=current_page,
                section_title=current_section,
                content=chunk_content,
                token_count=estimate_tokens(chunk_content),
            ))
            chunk_idx += 1
            current_chunk_text = []

    if current_chunk_text:
        chunk_content = "\n\n".join(current_chunk_text)
        chunks.append(ParsedChunk(
            chunk_index=chunk_idx,
            page_number=current_page,
            section_title=current_section,
            content=chunk_content,
            token_count=estimate_tokens(chunk_content),
        ))

    return max(1, current_page), chunks


def process_document(file_path: str, filename: str) -> ParsedDocument:
    """Master document processing orchestrator."""
    ext = os.path.splitext(filename)[1].lower()
    file_size = os.path.getsize(file_path)
    sha256_hash = compute_sha256(file_path)

    if ext == ".pdf":
        page_count, chunks = parse_pdf(file_path)
        file_type = "pdf"
    elif ext == ".docx":
        page_count, chunks = parse_docx(file_path)
        file_type = "docx"
    elif ext == ".txt":
        page_count, chunks = parse_txt(file_path)
        file_type = "txt"
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported extension {ext}"
        )

    return ParsedDocument(
        filename=filename,
        file_type=file_type,
        file_size=file_size,
        page_count=page_count,
        sha256_hash=sha256_hash,
        chunks=chunks,
    )
