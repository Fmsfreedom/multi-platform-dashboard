"""
ETL（PostgreSQL 版）—— 验证数据仓库能在 PostgreSQL 落地

复用 api_clients 拉取 + etl.TRANSFORMS 统一逻辑，
用 SQLAlchemy 引擎写入 PostgreSQL（本地测试容器 warehouse-pg-test）。

真实环境：将 DB_URL 替换为生产 PostgreSQL 连接串即可。
"""
import pandas as pd
from sqlalchemy import create_engine

from api_clients import ALL_CLIENTS
from etl import TRANSFORMS

# 本地测试容器（docker run ... -p 5433:5432）
DB_URL = "postgresql+psycopg2://analytics:analytics@localhost:5433/warehouse"


def run_postgres_etl():
    engine = create_engine(DB_URL)

    all_orders = []
    print("=" * 56)
    print("[1] Extract —— 从各平台 API 拉取订单（模拟）")
    print("=" * 56)
    for client in ALL_CLIENTS:
        raw = client.fetch_orders()
        unified = TRANSFORMS[client.platform_code](raw)
        unified["etl_time"] = pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")
        all_orders.append(unified)
        print(f"    {client.platform_name:<6} 拉取 {len(raw):>5} 笔订单")

    df = pd.concat(all_orders, ignore_index=True)

    print("\n[2] Load —— 写入 PostgreSQL 数据仓库")
    df.to_sql("fact_orders", engine, if_exists="append", index=False)

    platforms = pd.DataFrame(
        [{"platform_code": c.platform_code, "platform_name": c.platform_name} for c in ALL_CLIENTS]
    )
    platforms.to_sql("dim_platform", engine, if_exists="replace", index=False)

    print(f"    已写入 fact_orders {len(df)} 笔，dim_platform {len(platforms)} 行")
    return df


if __name__ == "__main__":
    run_postgres_etl()
