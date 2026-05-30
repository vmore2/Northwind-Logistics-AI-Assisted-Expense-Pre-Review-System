"""Policy PDF ingestion — extract text, chunk by section, embed, and store."""

from __future__ import annotations

import hashlib
import logging
import re
from pathlib import Path

import fitz  # PyMuPDF

from app.config import settings
from app.services.vector_store import add_policy_chunks, get_or_create_collection

logger = logging.getLogger(__name__)

# ── Document ID patterns ─────────────────────────────────────────────────
DOC_ID_PATTERN = re.compile(
    r"Document:\s*([\w-]+)\s",
    re.IGNORECASE,
)
SECTION_PATTERN = re.compile(
    r"^(\d+(?:\.\d+)*)\.\s",
    re.MULTILINE,
)


def extract_pdf_text(pdf_path: Path) -> str:
    """Extract all text from a PDF file."""
    doc = fitz.open(str(pdf_path))
    text = ""
    for page in doc:
        text += page.get_text() + "\n"
    doc.close()
    return text


def parse_document_id(text: str) -> str:
    """Extract the document ID (e.g., TEP-001) from the document text."""
    match = DOC_ID_PATTERN.search(text)
    if match:
        return match.group(1).strip()
    return "UNKNOWN"


def parse_document_title(text: str) -> str:
    """Extract the document title (first non-empty line)."""
    for line in text.split("\n"):
        line = line.strip()
        if line and not line.startswith("Document:") and len(line) > 5:
            return line
    return "Unknown Policy"


def chunk_text(
    text: str,
    doc_id: str,
    doc_title: str,
    chunk_size: int = 500,
    chunk_overlap: int = 100,
) -> list[dict]:
    """
    Chunk document text into overlapping segments.

    Strategy: Split by sections first (keeping section boundaries intact),
    then merge small sections or split large ones to target ~chunk_size words.
    """
    # Split by major sections (numbered headings like "1.", "2.1.", etc.)
    sections = re.split(r"(?=^\d+(?:\.\d+)*\.\s)", text, flags=re.MULTILINE)

    chunks = []
    current_section = ""
    current_words = 0
    chunk_index = 0

    for section in sections:
        section = section.strip()
        if not section:
            continue

        # Determine section number
        section_match = re.match(r"^(\d+(?:\.\d+)*)\.", section)
        section_num = section_match.group(1) if section_match else ""

        words = section.split()
        word_count = len(words)

        if current_words + word_count <= chunk_size:
            # Fits in current chunk
            current_section += "\n\n" + section if current_section else section
            current_words += word_count
        else:
            # Save current chunk
            if current_section.strip():
                chunk_id = f"{doc_id}_{chunk_index}"
                chunks.append({
                    "id": chunk_id,
                    "text": current_section.strip(),
                    "metadata": {
                        "doc_id": doc_id,
                        "doc_title": doc_title,
                        "section": f"§{section_num}" if section_num else "",
                        "chunk_index": chunk_index,
                        "chunk_id": chunk_id,
                    },
                })
                chunk_index += 1

            # Handle sections larger than chunk_size
            if word_count > chunk_size:
                # Split the large section
                for i in range(0, word_count, chunk_size - chunk_overlap):
                    sub_words = words[i : i + chunk_size]
                    sub_text = " ".join(sub_words)
                    chunk_id = f"{doc_id}_{chunk_index}"
                    chunks.append({
                        "id": chunk_id,
                        "text": sub_text,
                        "metadata": {
                            "doc_id": doc_id,
                            "doc_title": doc_title,
                            "section": f"§{section_num}" if section_num else "",
                            "chunk_index": chunk_index,
                            "chunk_id": chunk_id,
                        },
                    })
                    chunk_index += 1
                current_section = ""
                current_words = 0
            else:
                # Start new chunk with overlap from previous
                overlap_text = " ".join(current_section.split()[-chunk_overlap:]) if current_section else ""
                current_section = overlap_text + "\n\n" + section if overlap_text else section
                current_words = len(current_section.split())

    # Don't forget the last chunk
    if current_section.strip():
        chunk_id = f"{doc_id}_{chunk_index}"
        chunks.append({
            "id": chunk_id,
            "text": current_section.strip(),
            "metadata": {
                "doc_id": doc_id,
                "doc_title": doc_title,
                "section": "",
                "chunk_index": chunk_index,
                "chunk_id": chunk_id,
            },
        })

    return chunks


def ingest_policies(policies_dir: Path | None = None, force: bool = False) -> int:
    """
    Ingest all policy PDFs into the vector store.
    Returns number of chunks added.
    """
    policies_dir = policies_dir or settings.policies_dir

    if not policies_dir.exists():
        logger.error(f"Policies directory not found: {policies_dir}")
        return 0

    # Check if already ingested
    collection = get_or_create_collection()
    if collection.count() > 0 and not force:
        logger.info(f"Policies already ingested ({collection.count()} chunks) — skipping")
        return collection.count()

    pdf_files = sorted(policies_dir.glob("*.pdf"))
    if not pdf_files:
        logger.warning(f"No PDF files found in {policies_dir}")
        return 0

    logger.info(f"Ingesting {len(pdf_files)} policy PDFs from {policies_dir}")

    all_chunks = []
    for pdf_path in pdf_files:
        try:
            text = extract_pdf_text(pdf_path)

            # A single PDF may contain multiple documents (policies)
            # Split by document headers
            doc_sections = re.split(
                r"(?=(?:^|\n)[\w\s&]+(?:Policy|Plan|Schedule|Reference|Protocol|Notice|Code|Program)\s*\n\s*Document:)",
                text,
            )

            for doc_text in doc_sections:
                doc_text = doc_text.strip()
                if not doc_text or len(doc_text) < 100:
                    continue

                doc_id = parse_document_id(doc_text)
                doc_title = parse_document_title(doc_text)

                chunks = chunk_text(
                    doc_text,
                    doc_id,
                    doc_title,
                    chunk_size=settings.chunk_size,
                    chunk_overlap=settings.chunk_overlap,
                )

                logger.info(f"  {pdf_path.name} → {doc_id} ({doc_title}): {len(chunks)} chunks")
                all_chunks.extend(chunks)

        except Exception as e:
            logger.error(f"Error processing {pdf_path.name}: {e}")
            continue

    if all_chunks:
        total = add_policy_chunks(all_chunks)
        logger.info(f"Total chunks ingested: {total}")
        return total

    return 0
