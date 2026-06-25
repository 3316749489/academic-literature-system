from app.models.schemas import RagQuery, RagResponse
from app.db.sqlite import get_db
from app.core.config import settings


async def query_rag(body: RagQuery) -> RagResponse:
    db = await get_db()

    # Save user message
    await db.execute(
        "INSERT INTO messages (conversation_id, role, content) VALUES (?, 'user', ?)",
        (body.conversation_id, body.question),
    )
    await db.commit()

    # Get relevant literature markdown content
    literature_texts = await _get_literature_texts(db, body.literature_ids)
    sources = await _search_relevant_chunks(body.question, body.literature_ids)

    # Build prompt and call LLM
    answer = await _generate_answer(body.question, literature_texts, sources)

    # Save assistant message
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
    # TODO: Implement LanceDB + BM25 hybrid retrieval
    return []


async def _generate_answer(question: str, context: str, sources: list[dict]) -> str:
    from openai import AsyncOpenAI

    client = AsyncOpenAI(
        base_url=settings.llm_api_base,
        api_key=settings.llm_api_key,
    )

    system_prompt = """你是一个严谨的学术文献助手。请严格基于提供的文献内容回答问题。
- 如果文献中没有相关信息，请直接回答"当前文献未提及该内容"。
- 回答中引用文献内容时，注明出处（文献标题和段落位置）。
- 不要使用预训练知识补充回答。"""

    response = await client.chat.completions.create(
        model=settings.llm_model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"文献内容：\n{context[:16000]}\n\n问题：{question}"},
        ],
        temperature=0.3,
        max_tokens=2000,
    )
    return response.choices[0].message.content or ""
