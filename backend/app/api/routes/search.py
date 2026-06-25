from fastapi import APIRouter, Query, HTTPException
from pydantic import BaseModel
from app.services.search.orchestrator import search_all
from app.db.sqlite import get_db

router = APIRouter()


class ImportRequest(BaseModel):
    title: str
    authors: list[str] = []
    year: int | None = None
    doi: str | None = None
    arxiv_id: str | None = None
    abstract: str | None = None
    journal: str | None = None
    source: str = ""
    source_url: str | None = None
    open_access_url: str | None = None


@router.get("/")
async def search(
    q: str = Query(..., min_length=2, description="搜索关键词"),
    discipline: str = Query("all", description="学科: all, physics, medicine, chemistry, cs, biology, social"),
    max_results: int = Query(20, ge=5, le=50),
):
    """Search across multiple academic sources."""
    if discipline not in (
        "all", "physics", "medicine", "chemistry", "cs", "biology", "social"
    ):
        raise HTTPException(400, "不支持的学科过滤")

    results = await search_all(q, discipline, max_results)

    db = await get_db()
    imported_ids = set()
    for paper in results:
        if paper.doi:
            cursor = await db.execute("SELECT id FROM literature WHERE doi = ?", (paper.doi,))
            row = await cursor.fetchone()
            if row:
                imported_ids.add(paper.doi)
        if paper.arxiv_id and paper.doi not in imported_ids:
            cursor = await db.execute("SELECT id FROM literature WHERE arxiv_id = ?", (paper.arxiv_id,))
            row = await cursor.fetchone()
            if row:
                imported_ids.add(paper.doi or paper.arxiv_id)

    return {
        "query": q,
        "total": len(results),
        "results": [
            {
                "title": p.title,
                "authors": p.authors,
                "year": p.year,
                "doi": p.doi,
                "arxiv_id": p.arxiv_id,
                "abstract": p.abstract,
                "journal": p.journal,
                "source": p.source,
                "source_url": p.source_url,
                "citation_count": p.citation_count,
                "open_access_url": p.open_access_url,
                "tldr": p.tldr,
                "imported": (p.doi in imported_ids) or (p.arxiv_id in imported_ids),
            }
            for p in results
        ],
    }


@router.post("/import")
async def import_paper(body: ImportRequest):
    """Import a paper from search results into the local library."""
    db = await get_db()

    # Check duplicates
    if body.doi:
        cursor = await db.execute("SELECT id FROM literature WHERE doi = ?", (body.doi,))
        if await cursor.fetchone():
            raise HTTPException(400, "该文献已导入")

    if body.arxiv_id:
        cursor = await db.execute("SELECT id FROM literature WHERE arxiv_id = ?", (body.arxiv_id,))
        if await cursor.fetchone():
            raise HTTPException(400, "该文献已导入")

    authors_str = ", ".join(body.authors) if body.authors else None

    cursor = await db.execute(
        """INSERT INTO literature (title, authors, year, doi, arxiv_id, abstract, journal, source)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (body.title, authors_str, body.year, body.doi, body.arxiv_id,
         body.abstract, body.journal, body.source),
    )
    await db.commit()

    literature_id = cursor.lastrowid

    # Try to fetch open-access PDF in background
    import asyncio
    asyncio.create_task(_try_fetch_pdf(literature_id, body.open_access_url, body.arxiv_id))

    return {"id": literature_id, "title": body.title}


async def _try_fetch_pdf(lit_id: int, oa_url: str | None, arxiv_id: str | None):
    """Attempt to download OA PDF and parse it."""
    pdf_url = None
    if arxiv_id:
        pdf_url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"
    elif oa_url:
        pdf_url = oa_url

    if not pdf_url:
        return

    import httpx, uuid
    from app.core.config import settings
    from app.db.sqlite import get_db

    try:
        async with httpx.AsyncClient(timeout=60, follow_redirects=True) as client:
            resp = await client.get(pdf_url)
            resp.raise_for_status()
            content = resp.content
            if len(content) < 1000 or not content[:4] == b"%PDF":
                return

            file_id = uuid.uuid4().hex[:12]
            pdf_path = settings.upload_dir / f"{file_id}.pdf"
            pdf_path.write_bytes(content)

            from app.services.pdf_service import _parse_pdf
            markdown_content, _, _, _ = _parse_pdf(str(pdf_path))

            db = await get_db()
            await db.execute(
                "UPDATE literature SET file_path = ?, markdown_content = ? WHERE id = ?",
                (str(pdf_path), markdown_content, lit_id),
            )
            await db.commit()

            from app.services.rag_service import index_literature_chunks
            await index_literature_chunks(lit_id, markdown_content)

    except Exception:
        pass
