import httpx
from .base import BaseSearchEngine, PaperResult


class PubMedEngine(BaseSearchEngine):
    """PubMed Entrez API — free, essential for biomedical/life sciences."""

    name = "pubmed"

    async def search(self, query: str, max_results: int = 20) -> list[PaperResult]:
        async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
            # Step 1: Search for IDs
            resp = await client.get(
                "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi",
                params={
                    "db": "pubmed",
                    "term": query,
                    "retmax": min(max_results, 20),
                    "retmode": "json",
                    "sort": "relevance",
                },
            )
            resp.raise_for_status()
            id_list = resp.json().get("esearchresult", {}).get("idlist", [])

            if not id_list:
                return []

            # Step 2: Fetch details (inside same client)
            resp = await client.get(
                "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi",
                params={
                    "db": "pubmed",
                    "id": ",".join(id_list),
                    "retmode": "json",
                },
            )
            resp.raise_for_status()
            data = resp.json()

        results = []
        for pmid in id_list:
            p = data.get("result", {}).get(pmid, {})
            if not p:
                continue
            doi = None
            for aid in p.get("articleids", []):
                if aid.get("idtype") == "doi":
                    doi = aid.get("value")
            results.append(PaperResult(
                title=p.get("title", ""),
                authors=_extract_pubmed_authors(p),
                year=_safe_int(p.get("pubdate", "")[:4]),
                doi=doi,
                journal=p.get("fulljournalname") or p.get("source"),
                source="PubMed",
                source_url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}",
            ))
        return results


def _extract_pubmed_authors(p: dict) -> list[str]:
    authors = []
    for a in p.get("authors", []):
        name = a.get("name", "")
        if name:
            authors.append(name)
    return authors


def _safe_int(s: str) -> int | None:
    try:
        return int(s)
    except (ValueError, TypeError):
        return None
