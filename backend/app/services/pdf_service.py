import uuid
import shutil
from pathlib import Path
from fastapi import UploadFile, HTTPException
from app.core.config import settings
from app.db.sqlite import get_db
from app.models.schemas import LiteratureResponse


async def process_pdf(file: UploadFile) -> LiteratureResponse:
    # Validate file size
    contents = await file.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(contents) > max_bytes:
        raise HTTPException(status_code=400, detail=f"文件超过 {settings.max_upload_size_mb}MB 限制")

    # Save PDF
    file_id = uuid.uuid4().hex[:12]
    pdf_path = settings.upload_dir / f"{file_id}.pdf"
    pdf_path.write_bytes(contents)

    # Parse PDF with Docling
    markdown_content = await _parse_pdf_to_markdown(pdf_path)

    # Extract metadata with PyMuPDF
    title, authors, year = _extract_metadata(str(pdf_path))

    # Store in SQLite
    db = await get_db()
    cursor = await db.execute(
        """INSERT INTO literature (title, authors, year, file_path, markdown_content, source)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (title or file.filename, authors, year, str(pdf_path), markdown_content, "local_upload"),
    )
    await db.commit()

    literature_id = cursor.lastrowid

    # Index chunks into LanceDB (background, don't block response)
    import asyncio
    from app.services.rag_service import index_literature_chunks
    asyncio.create_task(index_literature_chunks(literature_id, markdown_content))

    return LiteratureResponse(
        id=literature_id,
        title=title or file.filename,
        authors=authors,
        year=year,
        file_path=str(pdf_path),
        source="local_upload",
    )


async def _parse_pdf_to_markdown(pdf_path: Path) -> str:
    try:
        from docling.document_converter import DocumentConverter
        converter = DocumentConverter()
        result = converter.convert(str(pdf_path))
        return result.document.export_to_markdown()
    except ImportError:
        return ""


def _extract_metadata(file_path: str) -> tuple[str | None, str | None, int | None]:
    try:
        import fitz
        doc = fitz.open(file_path)
        meta = doc.metadata
        doc.close()
        title = meta.get("title") or None
        authors = meta.get("author") or None
        year = None
        # Try to extract year from creation date or title
        if meta.get("creationDate"):
            import re
            match = re.search(r"(\d{4})", meta["creationDate"])
            if match:
                year = int(match.group(1))
        return title, authors, year
    except ImportError:
        return None, None, None
