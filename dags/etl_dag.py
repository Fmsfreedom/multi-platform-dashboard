"""
Apache Airflow DAG —— 多平台订单数据增量同步调度

生产环境由 Airflow 定时调度 ETL，实现数据仓库的增量更新。
本 DAG 调用项目内的 etl.run_etl()，从各平台 API 拉取 → 统一 → 写入数据仓库。

调度：每天 02:00（UTC）执行一次。
"""
import sys
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

# 将项目代码加入路径，便于导入 etl
sys.path.append("/opt/airflow/dags/multi-platform-dashboard")

from etl import run_etl  # noqa: E402

default_args = {
    "owner": "data-team",
    "depends_on_past": False,
    "email_on_failure": False,
    "retries": 3,
    "retry_delay": timedelta(minutes=5),
    "start_date": datetime(2024, 1, 1),
}


def extract_transform_load(**context):
    """从各平台 API 拉取 → 字段统一 → 写入数据仓库（增量）"""
    # 真实环境将 db_path 替换为 PostgreSQL 连接串
    df = run_etl(db_path="/opt/airflow/dags/multi-platform-dashboard/warehouse.db")
    return f"loaded {len(df)} orders"


with DAG(
    dag_id="multi_platform_etl",
    default_args=default_args,
    schedule_interval="0 2 * * *",  # 每天 02:00
    catchup=False,
    tags=["etl", "ecommerce", "multi-platform"],
) as dag:

    etl_task = PythonOperator(
        task_id="etl_all_platforms",
        python_callable=extract_transform_load,
    )

    etl_task
