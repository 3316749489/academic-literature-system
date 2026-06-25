import asyncio
from rapidfuzz import fuzz
from .base import PaperResult
from .openalex import OpenAlexEngine
from .semantic_scholar import SemanticScholarEngine
from .arxiv import ArxivEngine
from .pubmed import PubMedEngine

ENGINES = {
    "openalex": OpenAlexEngine(),
    "semantic_scholar": SemanticScholarEngine(),
    "arxiv": ArxivEngine(),
    "pubmed": PubMedEngine(),
}

DISCIPLINE_ENGINES = {
    "all":      ["openalex", "semantic_scholar", "arxiv", "pubmed"],
    "physics":  ["arxiv", "semantic_scholar", "openalex"],
    "medicine": ["pubmed", "semantic_scholar", "openalex"],
    "chemistry": ["openalex", "pubmed", "arxiv"],
    "cs":       ["arxiv", "semantic_scholar", "openalex"],
    "biology":  ["pubmed", "semantic_scholar", "openalex"],
    "social":   ["openalex", "semantic_scholar"],
}


async def _search_with_retry(engine, query: str, max_results: int, name: str) -> list[PaperResult]:
    """Retry a search up to 3 times with increasing delays."""
    delays = [2, 5, 10]  # seconds between retries
    last_error = None
    for attempt, delay in enumerate(delays):
        try:
            return await engine.search(query, max_results)
        except Exception as e:
            last_error = e
            msg = str(e)[:100]
            print(f"[Search] {name} attempt {attempt+1} failed: {msg}")
            if attempt < len(delays) - 1:
                await asyncio.sleep(delay)
    print(f"[Search] {name} all retries exhausted: {last_error}")
    return []


async def search_all(
    query: str,
    discipline: str = "all",
    max_results: int = 20,
) -> list[PaperResult]:
    """Search across multiple sources, deduplicate, and merge results."""
    engine_names = DISCIPLINE_ENGINES.get(discipline, DISCIPLINE_ENGINES["all"])

    # Run engines sequentially with retries (avoids all hitting rate limits at once)
    all_papers: list[PaperResult] = []
    for name in engine_names:
        engine = ENGINES[name]
        results = await _search_with_retry(engine, query, max_results, name)
        all_papers.extend(results)

    # Deduplicate & merge
    merged = _deduplicate(all_papers)

    # Sort by citation count descending
    merged.sort(key=lambda p: p.citation_count, reverse=True)
    return merged[:max_results]


def _deduplicate(papers: list[PaperResult]) -> list[PaperResult]:
    """Deduplicate by DOI > arXiv ID > title fuzzy match, merging fields."""
    merged: list[PaperResult] = []

    for paper in papers:
        matched = False
        for existing in merged:
            if _is_same_paper(paper, existing):
                _merge_into(existing, paper)
                matched = True
                break
        if not matched:
            merged.append(paper)

    return merged


def _is_same_paper(a: PaperResult, b: PaperResult) -> bool:
    if a.doi and b.doi and a.doi.lower() == b.doi.lower():
        return True
    if a.arxiv_id and b.arxiv_id and a.arxiv_id == b.arxiv_id:
        return True
    if a.title and b.title:
        a_title = a.title.lower().strip().rstrip(".")
        b_title = b.title.lower().strip().rstrip(".")
        if len(a_title) > 20 and len(b_title) > 20:
            ratio = fuzz.token_sort_ratio(a_title, b_title)
            if ratio > 85:
                return True
    return False


def _merge_into(target: PaperResult, source: PaperResult):
    if not target.abstract and source.abstract:
        target.abstract = source.abstract
    if not target.doi and source.doi:
        target.doi = source.doi
    if not target.arxiv_id and source.arxiv_id:
        target.arxiv_id = source.arxiv_id
    if not target.journal and source.journal:
        target.journal = source.journal
    if not target.open_access_url and source.open_access_url:
        target.open_access_url = source.open_access_url
    if not target.tldr and source.tldr:
        target.tldr = source.tldr
    if source.citation_count > target.citation_count:
        target.citation_count = source.citation_count
    if not target.year and source.year:
        target.year = source.year
    target_authors = {a.lower() for a in target.authors}
    for author in source.authors:
        if author.lower() not in target_authors:
            target.authors.append(author)
            target_authors.add(author.lower())
    if source.source and source.source not in target.source:
        target.source = f"{target.source}, {source.source}"
