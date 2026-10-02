"""Download a paper's PDF and pull out its text."""
import time
from pathlib import Path

import requests
from pypdf import PdfReader

from . import config


def download_pdf(arxiv_id: str, version: int, url: str) -> Path:
    """Download once and cache on disk; later runs reuse the file."""
    config.PDF_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = config.PDF_CACHE_DIR / f"{arxiv_id.replace('/', '_')}v{version}.pdf"
    if path.exists() and path.stat().st_size > 0:
        return path
    time.sleep(config.ARXIV_DELAY_SECONDS)
    resp = requests.get(url, headers={"User-Agent": config.USER_AGENT}, timeout=120)
    resp.raise_for_status()
    if not resp.content.startswith(b"%PDF"):
        raise ValueError(f"not a PDF: {url}")
    path.write_bytes(resp.content)
    return path


def pdf_text(path: Path) -> str:
    reader = PdfReader(path)
    return "\n".join(page.extract_text() or "" for page in reader.pages)
