from app.models.schemas import RagQuery, RagResponse
from app.db.sqlite import get_db
from app.core.config import settings

_embed_model = None


def _get_embed_model():
    global _embed_model
    if _embed_model is None:
        from sentence_transformers import SentenceTransformer
        _embed_model = SentenceTransformer(settings.embedding_model)
    return _embed_model


async def query_rag(body: RagQuery) -> RagResponse:
    db = await get_db()

    await db.execute(
        "INSERT INTO messages (conversation_id, role, content) VALUES (?, 'user', ?)",
        (body.conversation_id, body.question),
    )
    await db.commit()

    literature_texts = await _get_literature_texts(db, body.literature_ids)
    sources = await _search_relevant_chunks(body.question, body.literature_ids)
    answer = await _generate_answer(body.question, literature_texts, sources)

    import json
    await db.execute(
        "INSERT INTO messages (conversation_id, role, content, sources_json) VALUES (?, 'assistant', ?, ?)",
        (body.conversation_id, answer, json.dumps(sources, ensure_ascii=False)),
    )
    await db.commit()

    return RagResponse(
        answer=answer,
        sources=sources,
        conversation_id=body.conversation_id,
    )


async def index_literature_chunks(literature_id: int, markdown_content: str):
    """Split markdown into chunks and index them in LanceDB."""
    if not markdown_content:
        return

    from app.db.lancedb_client import get_collection
    table = get_collection()
    model = _get_embed_model()

    chunks = _split_markdown(markdown_content, chunk_size=512)
    if not chunks:
        return

    vectors = model.encode(chunks, normalize_embeddings=True).tolist()
    rows = [
        {
            "chunk_id": f"lit{literature_id}_chunk{i}",
            "literature_id": literature_id,
            "text": chunk,
            "page": 0,
            "section_title": "",
            "vector": vec,
        }
        for i, (chunk, vec) in enumerate(zip(chunks, vectors))
    ]

    import pyarrow as pa
    table.add(pa.table({
        "chunk_id": [r["chunk_id"] for r in rows],
        "literature_id": [r["literature_id"] for r in rows],
        "text": [r["text"] for r in rows],
        "page": [r["page"] for r in rows],
        "section_title": [r["section_title"] for r in rows],
        "vector": [r["vector"] for r in rows],
    }))


async def _get_literature_texts(db, literature_ids: list[int] | None) -> str:
    if literature_ids:
        placeholders = ",".join("?" * len(literature_ids))
        cursor = await db.execute(
            f"SELECT title, markdown_content FROM literature WHERE id IN ({placeholders})",
            literature_ids,
        )
    else:
        cursor = await db.execute("SELECT title, markdown_content FROM literature")
    rows = await cursor.fetchall()
    texts = []
    for row in rows:
        texts.append(f"## {row['title']}\n\n{row['markdown_content'] or ''}")
    return "\n\n---\n\n".join(texts)


async def _search_relevant_chunks(question: str, literature_ids: list[int] | None) -> list[dict]:
    """LanceDB vector search + local embedding."""
    try:
        from app.db.lancedb_client import get_collection
        table = get_collection()
        model = _get_embed_model()

        query_vec = model.encode(question, normalize_embeddings=True).tolist()

        results = table.search(query_vec).limit(5).to_list()
        return [
            {
                "text": r["text"][:300],
                "literature_id": r["literature_id"],
                "chunk_id": r["chunk_id"],
                "score": round(1 - r.get("_distance", 0), 4),
            }
            for r in results
        ]
    except Exception:
        return []


async def _generate_answer(question: str, context: str, sources: list[dict]) -> str:
    from openai import AsyncOpenAI

    client = AsyncOpenAI(
        base_url=settings.llm_api_base,
        api_key=settings.llm_api_key,
    )

    source_text = "\n".join(
        f"[{i+1}] {s['text']}" for i, s in enumerate(sources)
    ) if sources else "无相关片段"

    system_prompt = """你是一个严谨的学术文献助手。请严格基于提供的文献内容回答问题。
- 如果文献中没有相关信息，请直接回答"当前文献未提及该内容"。
- 回答中引用文献内容时，注明出处（文献标题和段落位置）。
- 不要使用预训练知识补充回答。"""

    response = await client.chat.completions.create(
        model=settings.llm_model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"相关片段：\n{source_text}\n\n文献全文：\n{context[:12000]}\n\n问题：{question}"},
        ],
        temperature=0.3,
        max_tokens=2000,
    )
    return response.choices[0].message.content or ""


def _split_markdown(text: str, chunk_size: int = 512) -> list[str]:
    """Split markdown by paragraphs, merging short ones."""
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks = []
    current = ""
    for para in paragraphs:
        if len(current) + len(para) < chunk_size:
            current += "\n\n" + para if current else para
        else:
            if current:
                chunks.append(current)
            current = para
    if current:
        chunks.append(current)
    return chunks
