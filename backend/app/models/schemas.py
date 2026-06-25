from pydantic import BaseModel, Field
from datetime import datetime


class LiteratureCreate(BaseModel):
    title: str
    authors: str | None = None
    year: int | None = None
    doi: str | None = None
    arxiv_id: str | None = None
    abstract: str | None = None
    journal: str | None = None
    source: str | None = None


class LiteratureResponse(BaseModel):
    id: int
    title: str
    authors: str | None = None
    year: int | None = None
    doi: str | None = None
    arxiv_id: str | None = None
    abstract: str | None = None
    journal: str | None = None
    source: str | None = None
    file_path: str | None = None
    markdown_content: str | None = None
    created_at: datetime | None = None


class ConversationCreate(BaseModel):
    literature_id: int | None = None
    title: str = "新对话"


class ConversationResponse(BaseModel):
    id: int
    literature_id: int | None = None
    title: str
    created_at: datetime | None = None


class MessageCreate(BaseModel):
    role: str = "user"
    content: str


class MessageResponse(BaseModel):
    id: int
    conversation_id: int
    role: str
    content: str
    sources_json: str | None = None
    created_at: datetime | None = None


class RagQuery(BaseModel):
    conversation_id: int
    question: str
    literature_ids: list[int] | None = None


class RagResponse(BaseModel):
    answer: str
    sources: list[dict] = []
    conversation_id: int
