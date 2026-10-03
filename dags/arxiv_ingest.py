"""Daily arXiv ingestion: pull new papers, then verify the run with data quality checks.

The tasks call the project's own virtualenv, so Airflow's environment never has to
import torch or sentence-transformers.
"""
from datetime import datetime, timedelta
from pathlib import Path

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

PROJECT = Path(__file__).resolve().parents[1]
PYTHON = PROJECT / ".venv" / "bin" / "python"
# Set the import path explicitly instead of relying on the editable-install .pth file:
# macOS can flag files under .venv as hidden, and Python 3.12 skips hidden .pth files.
RUN = f"cd {PROJECT} && PYTHONPATH={PROJECT / 'src'} {PYTHON} -m"

with DAG(
    dag_id="arxiv_ingest",
    description="Fetch, chunk, embed and store new arXiv ML papers",
    schedule="0 6 * * *",          # daily at 06:00, after arXiv's overnight announcement
    start_date=datetime(2026, 10, 1),
    catchup=False,
    max_active_runs=1,             # never let two runs write to the same tables at once
    default_args={"retries": 2, "retry_delay": timedelta(minutes=10)},
    tags=["arxiv-rag"],
) as dag:
    ingest = BashOperator(
        task_id="ingest",
        bash_command=f"{RUN} arxiv_rag.pipeline --max-papers 200",
        execution_timeout=timedelta(hours=2),
    )
    quality_checks = BashOperator(
        task_id="quality_checks",
        bash_command=f"{RUN} arxiv_rag.checks",
        retries=0,                 # a failed check is a signal, not a flake
    )
    ingest >> quality_checks
