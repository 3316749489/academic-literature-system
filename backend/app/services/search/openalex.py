import httpx
from .base import BaseSearchEngine, PaperResult


class OpenAlexEngine(BaseSearchEngine):
    """OpenAlex — free, no API key, covers 250M+ works across all disciplines."""

    name = "openalex"

    async def search(self, query: str, max_results: int = 20) -> list[PaperResult]:
        url = "https://api.openalex.org/works"
        params = {
            "search": query,
            "per_page": min(max_results, 50),
            "sort": "cited_by_count:desc",
        }
        async with httpx.AsyncClient(
            timeout=30,
            headers={"User-Agent": "mailto:academic-lit-system@example.com"},
            follow_redirects=True,
        ) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()

        results = []
        for w in data.get("results", []):
            doi = _extract_doi(w.get("ids", {}))
            results.append(PaperResult(
                title=_clean_html(w.get("title", "")),
                authors=_extract_authors(w.get("authorships", [])),
                year=w.get("publication_year"),
                doi=doi,
                abstract=_invert_abstract(w.get("abstract_inverted_index")),
                journal=_get_source(w),
                source="OpenAlex",
                source_url=w.get("id"),
                citation_count=w.get("cited_by_count", 0),
                open_access_url=w.get("open_access", {}).get("oa_url"),
            ))
        return results


def _extract_doi(ids: dict) -> str | None:
    doi = ids.get("doi", "")
    if doi:
        return doi.replace("https://doi.org/", "")
    return None


def _extract_authors(authorships: list) -> list[str]:
    return [
        a.get("author", {}).get("display_name", "")
        for a in authorships
        if a.get("author", {}).get("display_name")
    ]


def _invert_abstract(inverted: dict | None) -> str | None:
    """OpenAlex stores abstracts as inverted index: {word: [positions]}."""
    if not inverted:
        return None
    words = sorted(
        [(pos, word) for word, positions in inverted.items() for pos in positions]
    )
    return " ".join(w for _, w in words)


def _get_source(w: dict) -> str | None:
    """Extract journal/venue name."""
    loc = w.get("primary_location", {}) or {}
    src = loc.get("source", {}) or {}
    return src.get("display_name") or loc.get("landing_page_url") or None


def _clean_html(text: str) -> str:
    import re
    return re.sub(r"<[^>]+>", "", text)
