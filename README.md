# arxiv-rag

A retrieval-augmented generation (RAG) system over recent arXiv machine learning papers, built to measure its own accuracy: how often retrieval finds the right passage, and how often answers are grounded in their sources.

## Status

| Step | What | State |
|---|---|---|
| 1 | Ingestion pipeline: arXiv → PDF → clean → chunk → embed → Postgres/pgvector, scheduled with Airflow | done |
| 2 | Retrieval: vector vs. hybrid search vs. reranking | next |
| 3 | Cited answers, with "I don't know" when sources don't support an answer | |
| 4 | Evaluation: ground-truth set, retrieval metrics, LLM-as-judge, hallucination detection | |
| 5 | FastAPI + Docker, CI | |

## How ingestion works

```
arXiv API ──► download PDF ──► extract text ──► clean ──► chunk ──► embed ──► Postgres + pgvector
 (cs.LG,       (cached on      (pypdf)        (drop refs,  (250 words,  (bge-small,   papers / chunks /
 cs.CL, cs.AI)  disk)                          hyphens,     50 overlap,  384-d,        ingestion_runs
                                               page nums)   sentence-    normalized)
                                                            aligned)
```

- **Idempotent:** re-running skips papers already ingested; a new arXiv version of a paper is re-ingested and its chunks replaced atomically.
- **Fault-tolerant:** one broken PDF is marked `failed` with its error and the run continues.
- **Observable:** every run writes a row to `ingestion_runs`, and `arxiv_rag.checks` fails if the failure rate exceeds 20%, nothing was fetched, the newest paper is more than 4 days old, or a paper is marked ingested with no chunks.
- **Polite:** waits 3 seconds between arXiv requests, as arXiv asks of API clients.

The Airflow DAG (`dags/arxiv_ingest.py`) runs `ingest → quality_checks` daily at 06:00.

## Setup (macOS)

```bash
brew install postgresql@17 pgvector
brew services start postgresql@17
createdb arxiv_rag

python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"

.venv/bin/pytest                                         # unit tests
.venv/bin/python -m arxiv_rag.pipeline --max-papers 50   # ingest
.venv/bin/python -m arxiv_rag.checks                     # data quality checks
```

### Airflow

Airflow lives in its own virtualenv so its pinned dependencies don't clash with the ML stack:

```bash
python3 -m venv .venv-airflow
.venv-airflow/bin/pip install "apache-airflow==3.1.0" \
  --constraint https://raw.githubusercontent.com/apache/airflow/constraints-3.1.0/constraints-3.12.txt

export AIRFLOW_HOME=$PWD/.airflow AIRFLOW__CORE__DAGS_FOLDER=$PWD/dags AIRFLOW__CORE__LOAD_EXAMPLES=False
.venv-airflow/bin/airflow dags test arxiv_ingest   # one full run
.venv-airflow/bin/airflow standalone               # UI at http://localhost:8080
```

## Known issues

- pypdf mangles math-heavy pages (glued words, broken symbols). Comparing extractors is planned for step 4, where retrieval metrics can measure the difference.
