"""Ingestion pipeline: fetch -> download -> extract -> clean -> chunk -> embed -> store.

Run:  python -m arxiv_rag.pipeline --max-papers 50
"""
import argparse
import logging

from . import db
from .chunk import chunk_text
from .clean import clean_text
from .embed import embed_passages
from .extract import download_pdf, pdf_text
from .fetch import Paper, fetch_recent

log = logging.getLogger("arxiv_rag")

# Papers with less text than this are almost always scanned or broken PDFs.
MIN_WORDS = 500


def ingest_paper(conn, paper: Paper) -> int:
    """Process one paper end to end. Returns the number of chunks stored."""
    text = clean_text(pdf_text(download_pdf(paper.arxiv_id, paper.version, paper.pdf_url)))
    if len(text.split()) < MIN_WORDS:
        raise ValueError(f"only {len(text.split())} words extracted")
    # The title and abstract go first so every paper's summary is retrievable.
    chunks = chunk_text(f"{paper.title}. {paper.abstract} {text}")
    db.replace_chunks(conn, paper.arxiv_id, chunks, embed_passages(chunks))
    return len(chunks)


def run(max_papers: int) -> dict:
    with db.connect() as conn:
        db.init_schema(conn)
        run_id = db.start_run(conn)
        papers = fetch_recent(max_papers)
        todo = db.upsert_papers(conn, papers)
        log.info("fetched %d papers, %d need ingesting", len(papers), len(todo))

        ingested = failed = n_chunks = 0
        for i, paper in enumerate(todo, 1):
            try:
                n = ingest_paper(conn, paper)
                ingested += 1
                n_chunks += n
                log.info("[%d/%d] %s: %d chunks", i, len(todo), paper.arxiv_id, n)
            except Exception as e:  # one bad PDF must not stop the run
                conn.rollback()
                db.mark_failed(conn, paper.arxiv_id, f"{type(e).__name__}: {e}")
                failed += 1
                log.warning("[%d/%d] %s failed: %s", i, len(todo), paper.arxiv_id, e)

        counts = dict(n_fetched=len(papers), n_new=len(todo), n_ingested=ingested,
                      n_failed=failed, n_chunks=n_chunks)
        db.finish_run(conn, run_id, **counts)
        log.info("run %d done: %s", run_id, counts)
        return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--max-papers", type=int, default=50)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("pypdf").setLevel(logging.ERROR)  # noisy font warnings on many PDFs
    run(args.max_papers)


if __name__ == "__main__":
    main()
