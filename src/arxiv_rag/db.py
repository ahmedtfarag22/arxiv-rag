"""Postgres access: schema setup, paper/chunk writes, run bookkeeping."""
from pathlib import Path

import numpy as np
import psycopg
from pgvector.psycopg import register_vector

from . import config
from .fetch import Paper

SCHEMA = Path(__file__).resolve().parents[2] / "sql" / "schema.sql"


def connect() -> psycopg.Connection:
    conn = psycopg.connect(config.DATABASE_URL)
    conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
    register_vector(conn)
    return conn


def init_schema(conn: psycopg.Connection) -> None:
    conn.execute(SCHEMA.read_text())
    conn.commit()


def upsert_papers(conn: psycopg.Connection, papers: list[Paper]) -> list[Paper]:
    """Insert new papers and reset revised ones to 'pending'.
    Returns the papers that still need ingesting."""
    todo = []
    with conn.cursor() as cur:
        for p in papers:
            cur.execute("SELECT version, status FROM papers WHERE arxiv_id = %s", (p.arxiv_id,))
            row = cur.fetchone()
            if row and row[0] >= p.version and row[1] == "ingested":
                continue
            cur.execute(
                """
                INSERT INTO papers (arxiv_id, version, title, abstract, authors, categories,
                                    published_at, updated_at, pdf_url, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'pending')
                ON CONFLICT (arxiv_id) DO UPDATE SET
                    version = EXCLUDED.version, title = EXCLUDED.title,
                    abstract = EXCLUDED.abstract, authors = EXCLUDED.authors,
                    categories = EXCLUDED.categories, updated_at = EXCLUDED.updated_at,
                    pdf_url = EXCLUDED.pdf_url, status = 'pending', error = NULL
                """,
                (p.arxiv_id, p.version, p.title, p.abstract, p.authors, p.categories,
                 p.published_at, p.updated_at, p.pdf_url),
            )
            todo.append(p)
    conn.commit()
    return todo


def replace_chunks(conn: psycopg.Connection, arxiv_id: str,
                   chunks: list[str], embeddings: np.ndarray) -> None:
    """Swap a paper's chunks atomically and mark it ingested."""
    with conn.transaction():
        conn.execute("DELETE FROM chunks WHERE arxiv_id = %s", (arxiv_id,))
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO chunks (arxiv_id, chunk_index, content, n_words, embedding) "
                "VALUES (%s, %s, %s, %s, %s)",
                [(arxiv_id, i, c, len(c.split()), e) for i, (c, e) in enumerate(zip(chunks, embeddings))],
            )
        conn.execute(
            "UPDATE papers SET status = 'ingested', error = NULL, ingested_at = now() WHERE arxiv_id = %s",
            (arxiv_id,),
        )


def mark_failed(conn: psycopg.Connection, arxiv_id: str, error: str) -> None:
    conn.execute("UPDATE papers SET status = 'failed', error = %s WHERE arxiv_id = %s",
                 (error[:2000], arxiv_id))
    conn.commit()


def start_run(conn: psycopg.Connection) -> int:
    run_id = conn.execute("INSERT INTO ingestion_runs DEFAULT VALUES RETURNING id").fetchone()[0]
    conn.commit()
    return run_id


def finish_run(conn: psycopg.Connection, run_id: int, **counts: int) -> None:
    cols = ", ".join(f"{k} = %({k})s" for k in counts)
    conn.execute(f"UPDATE ingestion_runs SET finished_at = now(), {cols} WHERE id = %(id)s",
                 {**counts, "id": run_id})
    conn.commit()
