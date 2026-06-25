import uuid
from pathlib import Path
from fastapi import UploadFile, HTTPException
from app.core.config import settings
from app.db.sqlite import get_db
from app.models.schemas import LiteratureResponse


async def process_pdf(file: UploadFile) -> LiteratureResponse:
    contents = await file.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(contents) > max_bytes:
        raise HTTPException(status_code=400, detail=f"文件超过 {settings.max_upload_size_mb}MB 限制")

    file_id = uuid.uuid4().hex[:12]
    pdf_path = settings.upload_dir / f"{file_id}.pdf"
    pdf_path.write_bytes(contents)

    # Parse: try Docling, fall back to PyMuPDF
    markdown_content, title, authors, year = _parse_pdf(str(pdf_path))
    title = title or file.filename

    db = await get_db()
    cursor = await db.execute(
        """INSERT INTO literature (title, authors, year, file_path, markdown_content, source)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (title, authors, year, str(pdf_path), markdown_content, "local_upload"),
    )
    await db.commit()

    literature_id = cursor.lastrowid

    # Background: index into LanceDB
    import asyncio
    from app.services.rag_service import index_literature_chunks
    asyncio.create_task(index_literature_chunks(literature_id, markdown_content))

    return LiteratureResponse(
        id=literature_id,
        title=title,
        authors=authors,
        year=year,
        file_path=str(pdf_path),
        source="local_upload",
    )


def _parse_pdf(file_path: str) -> tuple[str, str | None, str | None, int | None]:
    """Parse PDF with PyMuPDF. Falls back to Docling if available and needed."""
    # Try Docling first
    try:
        from docling.document_converter import DocumentConverter
        converter = DocumentConverter()
        result = converter.convert(file_path)
        text = result.document.export_to_markdown()
        title = _extract_title(text)
        return text, title, None, None
    except Exception:
        pass

    # Fallback: PyMuPDF direct text extraction
    return _parse_with_pymupdf(file_path)


def _parse_with_pymupdf(file_path: str) -> tuple[str, str | None, str | None, int | None]:
    import fitz
    doc = fitz.open(file_path)
    meta = doc.metadata
    title = meta.get("title") or None
    authors = meta.get("author") or None

    year = None
    if meta.get("creationDate"):
        import re
        m = re.search(r"(\d{4})", meta["creationDate"])
        if m:
            year = int(m.group(1))

    # Extract text page by page
    pages = []
    for i, page in enumerate(doc):
        text = page.get_text("text")
        if text.strip():
            pages.append(f"## 第 {i+1} 页\n\n{text.strip()}")

    doc.close()
    md = "\n\n".join(pages)

    if not title and pages:
        title = _extract_title(pages[0])

    return md, title, authors, year


def _extract_title(text: str) -> str | None:
    """Extract first meaningful line as title."""
    for line in text.split("\n"):
        line = line.strip().lstrip("#").strip()
        if len(line) > 5 and not line.startswith("!["):
            return line[:200]
    return None
