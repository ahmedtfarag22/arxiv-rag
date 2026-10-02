"""Query the arXiv API for recent papers."""
import re
import time
from dataclasses import dataclass
from datetime import datetime

import feedparser
import requests

from . import config

_ID_RE = re.compile(r"arxiv\.org/abs/(?P<id>.+?)v(?P<version>\d+)$")


@dataclass
class Paper:
    arxiv_id: str
    version: int
    title: str
    abstract: str
    authors: list[str]
    categories: list[str]
    published_at: datetime
    updated_at: datetime
    pdf_url: str


def _squash(text: str) -> str:
    return " ".join(text.split())


def parse_feed(xml: str) -> list[Paper]:
    """Turn an arXiv Atom response into Paper objects."""
    papers = []
    for e in feedparser.parse(xml).entries:
        m = _ID_RE.search(e.id)
        if not m:
            continue
        pdf_url = next((l.href for l in e.get("links", []) if l.get("type") == "application/pdf"), None)
        if pdf_url is None:
            continue
        papers.append(Paper(
            arxiv_id=m["id"],
            version=int(m["version"]),
            title=_squash(e.title),
            abstract=_squash(e.summary),
            authors=[a.name for a in e.authors],
            categories=[t.term for t in e.get("tags", [])],
            published_at=datetime.fromisoformat(e.published.replace("Z", "+00:00")),
            updated_at=datetime.fromisoformat(e.updated.replace("Z", "+00:00")),
            pdf_url=pdf_url,
        ))
    return papers


def fetch_recent(max_results: int, page_size: int = 100) -> list[Paper]:
    """Newest papers across the configured categories, newest first."""
    query = " OR ".join(f"cat:{c}" for c in config.CATEGORIES)
    papers: list[Paper] = []
    for start in range(0, max_results, page_size):
        if start:
            time.sleep(config.ARXIV_DELAY_SECONDS)
        resp = requests.get(
            config.ARXIV_API_URL,
            params={
                "search_query": query,
                "sortBy": "submittedDate",
                "sortOrder": "descending",
                "start": start,
                "max_results": min(page_size, max_results - start),
            },
            headers={"User-Agent": config.USER_AGENT},
            timeout=60,
        )
        resp.raise_for_status()
        page = parse_feed(resp.text)
        if not page:
            break
        papers.extend(page)
    return papers
