from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class PaperResult:
    title: str
    authors: list[str] = field(default_factory=list)
    year: int | None = None
    doi: str | None = None
    arxiv_id: str | None = None
    abstract: str | None = None
    journal: str | None = None
    source: str = ""
    source_url: str | None = None
    citation_count: int = 0
    open_access_url: str | None = None
    tldr: str | None = None  # Semantic Scholar TLDR summary


class BaseSearchEngine(ABC):
    """Abstract base for academic search engines."""

    name: str = "base"

    @abstractmethod
    async def search(self, query: str, max_results: int = 20) -> list[PaperResult]:
        ...
