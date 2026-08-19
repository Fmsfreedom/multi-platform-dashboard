"""
Apache Airflow DAG —— 现代数据栈全流程编排（Airbyte → dbt）

生产环境由 Airflow 编排整条数据流水线：
1. Airbyte 同步：从各平台 API 抽取原始数据到 Postgres raw 层（增量）
2. dbt 转换：在 Postgres 内做 raw → staging → marts 分层建模

调度：每天 02:00（UTC）执行。
"""
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator

# 生产环境可改用 Airbyte 官方 provider 的 AirbyteTriggerSyncOperator
# from airflow.providers.airbyte.operators.airbyte import AirbyteTriggerSyncOperator

default_args = {
    "owner": "data-team",
    "depends_on_past": False,
    "email_on_failure": False,
    "retries": 3,
    "retry_delay": timedelta(minutes=5),
    "start_date": datetime(2024, 1, 1),
}

with DAG(
    dag_id="modern_data_stack_pipeline",
    default_args=default_args,
    schedule_interval="0 2 * * *",  # 每天 02:00
    catchup=False,
    tags=["modern-data-stack", "airbyte", "dbt", "postgres"],
) as dag:

    # ---- 阶段 1：Airbyte 同步（各平台 API → Postgres raw 层）----
    # 生产环境用 AirbyteTriggerSyncOperator 分别触发各平台同步；
    # 此处用 BashOperator 调 Airbyte API 示意，connection_id 为 Airbyte 中配置的连接 ID。
    sync_all = BashOperator(
        task_id="airbyte_sync_all_platforms",
        bash_command=(
            "curl -s -X POST http://airbyte-server:8001/api/v1/connections/sync "
            "-H 'Content-Type: application/json' "
            "-d '{\"connectionId\": \"<taobao-connection-id>\"}' && "
            "curl -s -X POST http://airbyte-server:8001/api/v1/connections/sync "
            "-H 'Content-Type: application/json' "
            "-d '{\"connectionId\": \"<pdd-connection-id>\"}'"
        ),
    )

    # ---- 阶段 2：dbt 转换（raw → staging → marts）----
    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=(
            "cd /opt/airflow/dags/multi-platform-dashboard && "
            "dbt run --project-dir dbt --profiles-dir dbt && "
            "dbt test --project-dir dbt --profiles-dir dbt"
        ),
    )

    sync_all >> dbt_run
