-- Schema for the arXiv RAG corpus. Safe to run repeatedly.

CREATE EXTENSION IF NOT EXISTS vector;

-- One row per arXiv paper. `version` lets us re-ingest when a paper is revised.
CREATE TABLE IF NOT EXISTS papers (
    arxiv_id      TEXT PRIMARY KEY,          -- e.g. 2409.01234 (no version suffix)
    version       INT NOT NULL,              -- e.g. 2 for 2409.01234v2
    title         TEXT NOT NULL,
    abstract      TEXT NOT NULL,
    authors       TEXT[] NOT NULL,
    categories    TEXT[] NOT NULL,
    published_at  TIMESTAMPTZ NOT NULL,
    updated_at    TIMESTAMPTZ NOT NULL,
    pdf_url       TEXT NOT NULL,
    status        TEXT NOT NULL DEFAULT 'pending'
                  CHECK (status IN ('pending', 'ingested', 'failed')),
    error         TEXT,
    ingested_at   TIMESTAMPTZ
);

-- Retrieval units. Embeddings are 384-d (BAAI/bge-small-en-v1.5), L2-normalized.
CREATE TABLE IF NOT EXISTS chunks (
    id           BIGSERIAL PRIMARY KEY,
    arxiv_id     TEXT NOT NULL REFERENCES papers(arxiv_id) ON DELETE CASCADE,
    chunk_index  INT NOT NULL,
    content      TEXT NOT NULL,
    n_words      INT NOT NULL,
    embedding    vector(384) NOT NULL,
    UNIQUE (arxiv_id, chunk_index)
);

CREATE INDEX IF NOT EXISTS chunks_embedding_hnsw
    ON chunks USING hnsw (embedding vector_cosine_ops);

-- One row per pipeline run, so failures and volume changes are visible.
CREATE TABLE IF NOT EXISTS ingestion_runs (
    id           BIGSERIAL PRIMARY KEY,
    started_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at  TIMESTAMPTZ,
    n_fetched    INT NOT NULL DEFAULT 0,
    n_new        INT NOT NULL DEFAULT 0,
    n_ingested   INT NOT NULL DEFAULT 0,
    n_failed     INT NOT NULL DEFAULT 0,
    n_chunks     INT NOT NULL DEFAULT 0
);
