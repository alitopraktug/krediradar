"""Günlük akış. Adımlar krediradar/pipeline.py ile aynı listeden gelir."""
import shlex
import sys
from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, chain

sys.path.insert(0, "/opt/krediradar")
from krediradar.pipeline import steps  # noqa: E402

with DAG(
    dag_id="krediradar_daily",
    schedule="@daily",
    start_date=datetime(2026, 12, 1),
    catchup=False,
    max_active_runs=1,  # DuckDB dosyasına aynı anda tek akış yazmalı
    default_args={"retries": 1, "retry_delay": timedelta(minutes=2)},
    doc_md="Veriyi yükler, dönüştürür, kontrol eder, kredileri puanlar ve veri kaymasını ölçer.",
):
    # Uygulama, Airflow'un paketleriyle çakışmamak için kendi ortamında çalışır.
    tasks = [
        BashOperator(task_id=name, bash_command=shlex.join(command), cwd="/opt/krediradar")
        for name, command in steps(with_training=False, python="/opt/venv/bin/python")
    ]
    chain(*tasks)
