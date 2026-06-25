import re
import httpx
from .base import BaseSearchEngine, PaperResult


class ArxivEngine(BaseSearchEngine):
    """arXiv API — free, no key, essential for physics/math/CS."""

    name = "arxiv"

    async def search(self, query: str, max_results: int = 20) -> list[PaperResult]:
        url = "https://export.arxiv.org/api/query"
        params = {
            "search_query": f"all:{query}",
            "start": 0,
            "max_results": min(max_results, 30),
            "sortBy": "relevance",
        }
        async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()

        return _parse_arxiv_xml(resp.text)


def _parse_arxiv_xml(xml: str) -> list[PaperResult]:
    import xml.etree.ElementTree as ET
    ns = {
        "atom": "http://www.w3.org/2005/Atom",
        "arxiv": "http://arxiv.org/schemas/atom",
    }
    results = []
    root = ET.fromstring(xml)
    for entry in root.findall("atom:entry", ns):
        title = _tag_text(entry, "atom:title", ns)
        abstract = _tag_text(entry, "atom:summary", ns)
        arxiv_id = _extract_arxiv_id(_tag_text(entry, "atom:id", ns))

        authors = [
            _tag_text(a, "atom:name", ns) or ""
            for a in entry.findall("atom:author", ns)
        ]

        published = _tag_text(entry, "atom:published", ns) or ""
        year = int(published[:4]) if published else None

        doi = None
        for link in entry.findall("atom:link", ns):
            href = link.attrib.get("href", "")
            doi_match = re.search(r"10\.\d{4,}/[^\s]+", href)
            if doi_match:
                doi = doi_match.group(0)
                break

        journal = _tag_text(entry, "arxiv:journal_ref", ns)

        results.append(PaperResult(
            title=title.strip() if title else "",
            authors=authors,
            year=year,
            doi=doi,
            arxiv_id=arxiv_id,
            abstract=abstract.strip() if abstract else None,
            journal=journal,
            source="arXiv",
            source_url=f"https://arxiv.org/abs/{arxiv_id}" if arxiv_id else None,
        ))
    return results


def _tag_text(entry, tag: str, ns: dict) -> str | None:
    el = entry.find(tag, ns)
    return el.text.strip() if el is not None and el.text else None


def _extract_arxiv_id(id_url: str | None) -> str | None:
    if not id_url:
        return None
    m = re.search(r"abs/([\w.\-]+)$", id_url)
    return m.group(1) if m else None
