from fastapi import APIRouter, UploadFile, File, HTTPException
from app.models.schemas import LiteratureCreate, LiteratureResponse
from app.db.sqlite import get_db

router = APIRouter()


@router.get("/", response_model=list[LiteratureResponse])
async def list_literature(page: int = 1, size: int = 20):
    db = await get_db()
    offset = (page - 1) * size
    cursor = await db.execute(
        "SELECT * FROM literature ORDER BY created_at DESC LIMIT ? OFFSET ?",
        (size, offset),
    )
    rows = await cursor.fetchall()
    return [dict(row) for row in rows]


@router.get("/{literature_id}", response_model=LiteratureResponse)
async def get_literature(literature_id: int):
    db = await get_db()
    cursor = await db.execute("SELECT * FROM literature WHERE id = ?", (literature_id,))
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="文献不存在")
    return dict(row)


@router.post("/upload", response_model=LiteratureResponse)
async def upload_pdf(file: UploadFile = File(...)):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="仅支持 PDF 文件")
    from app.services.pdf_service import process_pdf
    return await process_pdf(file)


@router.delete("/{literature_id}")
async def delete_literature(literature_id: int):
    db = await get_db()
    cursor = await db.execute("DELETE FROM literature WHERE id = ?", (literature_id,))
    await db.commit()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="文献不存在")
    return {"deleted": literature_id}
