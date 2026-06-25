from fastapi import APIRouter
from pydantic import BaseModel
from app.db.sqlite import get_db
from app.core.config import settings

router = APIRouter()


def _get_defaults() -> dict:
    return {
        "llm_api_base": settings.llm_api_base,
        "llm_api_key": settings.llm_api_key,
        "llm_model": settings.llm_model,
        "embedding_model": settings.embedding_model,
    }


class ConfigUpdate(BaseModel):
    llm_api_base: str
    llm_api_key: str
    llm_model: str
    embedding_model: str


@router.get("/config")
async def get_config() -> dict:
    """Get current config. API key is masked."""
    db = await get_db()
    defaults = _get_defaults()
    result = {}
    for key in defaults:
        cursor = await db.execute("SELECT value FROM app_config WHERE key = ?", (key,))
        row = await cursor.fetchone()
        value = row["value"] if row else defaults[key]
        if key == "llm_api_key" and value:
            value = value[:8] + "****" + value[-4:] if len(value) > 12 else "***"
        result[key] = value
    return result


@router.put("/config")
async def update_config(body: ConfigUpdate) -> dict:
    """Update LLM config. Skips masked values (containing '****')."""
    db = await get_db()
    data = body.model_dump()
    for key, value in data.items():
        # Never save masked keys
        if "****" in value:
            continue
        await db.execute(
            "INSERT INTO app_config (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
    await db.commit()
    from app.services.rag_service import clear_config_cache
    clear_config_cache()
    return {"status": "ok"}
