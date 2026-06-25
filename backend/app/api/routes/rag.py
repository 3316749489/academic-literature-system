from fastapi import APIRouter, HTTPException
from app.models.schemas import (
    RagQuery, RagResponse,
    ConversationCreate, ConversationResponse,
    MessageCreate, MessageResponse,
)
from app.db.sqlite import get_db

router = APIRouter()


# -- Conversations --

@router.post("/conversations", response_model=ConversationResponse)
async def create_conversation(body: ConversationCreate):
    db = await get_db()
    cursor = await db.execute(
        "INSERT INTO conversations (literature_id, title) VALUES (?, ?)",
        (body.literature_id, body.title),
    )
    await db.commit()
    return {"id": cursor.lastrowid, "literature_id": body.literature_id, "title": body.title}


@router.get("/conversations", response_model=list[ConversationResponse])
async def list_conversations():
    db = await get_db()
    cursor = await db.execute("SELECT * FROM conversations ORDER BY created_at DESC")
    rows = await cursor.fetchall()
    return [dict(row) for row in rows]


@router.get("/conversations/{conv_id}/messages", response_model=list[MessageResponse])
async def get_messages(conv_id: int):
    db = await get_db()
    cursor = await db.execute(
        "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC",
        (conv_id,),
    )
    rows = await cursor.fetchall()
    return [dict(row) for row in rows]


# -- RAG Q&A --

@router.post("/query", response_model=RagResponse)
async def rag_query(body: RagQuery):
    from app.services.rag_service import query_rag
    return await query_rag(body)
