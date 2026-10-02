"""Data quality checks on the latest ingestion run. Exits non-zero if any fail.

Run:  python -m arxiv_rag.checks
"""
import sys

from . import db

MAX_FAILURE_RATE = 0.2   # more than 1 in 5 PDFs failing means something upstream broke
MAX_STALENESS_DAYS = 4   # arXiv posts on weekdays, so allow for long weekends


def run_checks(conn) -> list[str]:
    """Return a list of failure messages (empty means all checks passed)."""
    failures = []

    run = conn.execute(
        "SELECT id, finished_at, n_fetched, n_new, n_failed FROM ingestion_runs ORDER BY id DESC LIMIT 1"
    ).fetchone()
    if run is None:
        return ["no ingestion runs recorded"]
    run_id, finished_at, n_fetched, n_new, n_failed = run

    if finished_at is None:
        failures.append(f"run {run_id} never finished")
    if n_fetched == 0:
        failures.append(f"run {run_id} fetched 0 papers from arXiv")
    if n_new and n_failed / n_new > MAX_FAILURE_RATE:
        failures.append(f"run {run_id}: {n_failed}/{n_new} papers failed (> {MAX_FAILURE_RATE:.0%})")

    stale_days = conn.execute(
        "SELECT extract(epoch FROM now() - max(published_at)) / 86400 FROM papers WHERE status = 'ingested'"
    ).fetchone()[0]
    if stale_days is None:
        failures.append("no ingested papers")
    elif stale_days > MAX_STALENESS_DAYS:
        failures.append(f"newest ingested paper is {stale_days:.1f} days old (> {MAX_STALENESS_DAYS})")

    orphans = conn.execute(
        "SELECT count(*) FROM papers p WHERE status = 'ingested' "
        "AND NOT EXISTS (SELECT 1 FROM chunks c WHERE c.arxiv_id = p.arxiv_id)"
    ).fetchone()[0]
    if orphans:
        failures.append(f"{orphans} papers marked ingested but have no chunks")

    return failures


def main() -> None:
    with db.connect() as conn:
        failures = run_checks(conn)
    for f in failures:
        print(f"CHECK FAILED: {f}")
    if failures:
        sys.exit(1)
    print("all checks passed")


if __name__ == "__main__":
    main()
