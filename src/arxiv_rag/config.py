"""Settings, overridable with environment variables."""
import os
from pathlib import Path

DATABASE_URL = os.environ.get("ARXIV_RAG_DB", "postgresql://localhost/arxiv_rag")

# arXiv categories to pull from.
CATEGORIES = os.environ.get("ARXIV_RAG_CATEGORIES", "cs.LG,cs.CL,cs.AI").split(",")

# arXiv asks API clients to wait 3 seconds between requests.
ARXIV_API_URL = "http://export.arxiv.org/api/query"
ARXIV_DELAY_SECONDS = 3.0
USER_AGENT = "arxiv-rag/0.1 (student research project)"

EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
EMBEDDING_DIM = 384

# bge-small handles 512 tokens; ~250 words stays safely under that.
CHUNK_WORDS = 250
CHUNK_OVERLAP_WORDS = 50

PDF_CACHE_DIR = Path(os.environ.get("ARXIV_RAG_PDF_DIR", Path(__file__).resolve().parents[2] / "data" / "pdfs"))
