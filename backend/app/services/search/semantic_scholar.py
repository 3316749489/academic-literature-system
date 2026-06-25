import httpx
from .base import BaseSearchEngine, PaperResult


class SemanticScholarEngine(BaseSearchEngine):
    """Semantic Scholar — free, good for CS/bio, provides TLDR summaries."""

    name = "semantic_scholar"

    async def search(self, query: str, max_results: int = 20) -> list[PaperResult]:
        url = "https://api.semanticscholar.org/graph/v1/paper/search"
        params = {
            "query": query,
            "limit": min(max_results, 50),
            "fields": "title,authors,year,externalIds,abstract,journal,citationCount,openAccessPdf,tldr",
        }
        async with httpx.AsyncClient(
            timeout=30,
            headers={"User-Agent": "Academic-Literature-System/1.0"},
            follow_redirects=True,
        ) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()

        results = []
        for p in data.get("data", []):
            ext = p.get("externalIds", {}) or {}
            doi = ext.get("DOI")
            arxiv_id = ext.get("ArXiv")
            tldr = p.get("tldr") or {}
            results.append(PaperResult(
                title=p.get("title", ""),
                authors=[a.get("name", "") for a in (p.get("authors") or [])],
                year=p.get("year"),
                doi=doi,
                arxiv_id=arxiv_id,
                abstract=p.get("abstract"),
                journal=(p.get("journal") or {}).get("name") if p.get("journal") else None,
                source="Semantic Scholar",
                source_url=f"https://api.semanticscholar.org/{p.get('paperId', '')}",
                citation_count=p.get("citationCount", 0),
                tldr=tldr.get("text"),
            ))
        return results
