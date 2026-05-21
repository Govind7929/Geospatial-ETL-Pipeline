from datetime import datetime, timedelta
from pathlib import Path

from airflow import DAG
from airflow.operators.bash import BashOperator


PROJECT_ROOT = Path(__file__).resolve().parent

default_args = {
    "owner": "govind_charde",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="geospatial_maharashtra_etl",
    default_args=default_args,
    description="Geospatial ETL pipeline for Maharashtra using Google Earth Engine",
    schedule="@monthly",
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=["geospatial", "gee", "maharashtra", "data-engineering"],
) as dag:
    run_geospatial_etl = BashOperator(
        task_id="run_geospatial_etl_pipeline",
        bash_command="python -m src.run_pipeline",
        cwd=str(PROJECT_ROOT),
    )
