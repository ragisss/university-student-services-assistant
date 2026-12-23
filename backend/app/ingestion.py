"""Extract and index policy documents for the live-ingestion flow."""

import io
from pathlib import Path

from .rag import policy_retriever


MAX_UPLOAD_BYTES = 5 * 1024 * 1024
SUPPORTED_SUFFIXES = {".txt", ".md", ".pdf"}


def extract_policy_text(filename: str, payload: bytes) -> tuple[str, str]:
    """Validate a small policy upload and return its safe name and text."""
    safe_name = Path(filename.replace("\\", "/")).name
    suffix = Path(safe_name).suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise ValueError("Upload a .txt, .md, or text-based .pdf policy file.")
    if len(payload) > MAX_UPLOAD_BYTES:
        raise ValueError("Policy uploads are limited to 5 MiB.")
    if not payload:
        raise ValueError("The uploaded policy file is empty.")

    if suffix == ".pdf":
        try:
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(payload), strict=False)
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception as exc:
            raise ValueError("Could not extract text from this PDF.") from exc
    else:
        text = payload.decode("utf-8", errors="replace")

    if len(text.strip()) < 20:
        raise ValueError("The file contains too little extractable policy text.")
    return safe_name, text


def ingest_policy_document(filename: str, payload: bytes) -> dict:
    """Extract a supported file, then index its passages for cited retrieval."""
    safe_name, text = extract_policy_text(filename, payload)
    title = Path(safe_name).stem.replace("_", " ").title()
    chunks_indexed = policy_retriever.add_document(
        source=safe_name,
        title=title,
        text=text,
    )
    return {
        "filename": safe_name,
        "chunks_indexed": chunks_indexed,
        "message": "Policy source indexed for the demo.",
    }
