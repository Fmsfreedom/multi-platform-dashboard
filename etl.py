"""
ETL：多平台订单数据抽取 → 清洗统一 → 写入本地数据仓库

流程：
    1. Extract   ：调用各平台 API 客户端拉取订单（模拟）
    2. Transform ：将各平台异构字段映射/清洗为统一标准字段
    3. Load      ：写入本地数据仓库（表结构见 warehouse/schema.sql）

真实环境说明：
    此流程会由定时任务（cron / Airflow）周期性执行，实现「增量更新」。
    本项目用 etl_time 字段记录加载时间，模拟增量更新的追踪。
"""
import os
import sqlite3

import pandas as pd

from api_clients import ALL_CLIENTS


# ---------- 各平台异构字段 → 统一字段 的映射 ----------
def transform_taobao(df):
    return pd.DataFrame(
        {
            "platform_code": "taobao",
            "order_no": df["tid"],
            "product_name": df["title"],
            "sku_id": df["sku_properties"],
            "buyer_id": df["buyer_nick"],
            "unit_price": df["price"],
            "quantity": df["num"],
            "gmv": df["payment"],
            "order_time": df["created"],
            "source": "淘宝",
        }
    )


def transform_pdd(df):
    return pd.DataFrame(
        {
            "platform_code": "pdd",
            "order_no": df["order_sn"],
            "product_name": df["goods_name"],
            "sku_id": df["sku_id"],
            "buyer_id": df["buyer_phone"],
            "unit_price": df["goods_price"],
            "quantity": df["goods_count"],
            "gmv": df["order_amount"],
            "order_time": df["order_create_time"],
            "source": "拼多多",
        }
    )


def transform_douyin(df):
    return pd.DataFrame(
        {
            "platform_code": "douyin",
            "order_no": df["order_id"],
            "product_name": df["product_title"],
            "sku_id": df["sku_id"],
            "buyer_id": df["buyer_open_id"],
            "unit_price": df["price"],
            "quantity": df["quantity"],
            "gmv": df["pay_amount"],
            "order_time": df["create_time"],
            "source": df["source"],  # 抖音保留来源：直播/短视频/商品卡/搜索
        }
    )


def transform_1688(df):
    return pd.DataFrame(
        {
            "platform_code": "1688",
            "order_no": df["orderId"],
            "product_name": df["productName"],
            "sku_id": df["specId"],
            "buyer_id": df["buyerMemberId"],
            "unit_price": df["wholesalePrice"],
            "quantity": df["quantity"],
            "gmv": df["totalAmount"],
            "order_time": df["gmtCreate"],
            "source": "1688",
        }
    )


TRANSFORMS = {
    "taobao": transform_taobao,
    "pdd": transform_pdd,
    "douyin": transform_douyin,
    "1688": transform_1688,
}

PLATFORM_NAMES = {"taobao": "淘宝", "pdd": "拼多多", "douyin": "抖音", "1688": "1688"}


def run_etl(db_path="warehouse.db"):
    conn = sqlite3.connect(db_path)

    # 建表
    schema_path = os.path.join("warehouse", "schema.sql")
    with open(schema_path, encoding="utf-8") as f:
        conn.executescript(f.read())

    etl_time = pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")
    all_orders = []

    print("=" * 56)
    print("[1] Extract  —— 从各平台 API 拉取订单（模拟）")
    print("=" * 56)
    for client in ALL_CLIENTS:
        raw = client.fetch_orders()
        unified = TRANSFORMS[client.platform_code](raw)
        unified["etl_time"] = etl_time
        all_orders.append(unified)
        print(f"    {client.platform_name:<6} 拉取 {len(raw):>5} 笔订单")

    df = pd.concat(all_orders, ignore_index=True)

    print("\n[2] Transform —— 异构字段统一为标准 schema")
    print(f"    统一后字段：{list(df.columns)}")

    # 写事实表
    df.to_sql("fact_orders", conn, if_exists="append", index=False)

    # 写维度表
    platforms = pd.DataFrame(
        [{"platform_code": c.platform_code, "platform_name": c.platform_name} for c in ALL_CLIENTS]
    )
    platforms.to_sql("dim_platform", conn, if_exists="replace", index=False)

    conn.commit()
    conn.close()

    print("\n[3] Load —— 写入本地数据仓库")
    print(f"    本次加载 {len(df)} 笔订单 → {db_path}")
    return df


if __name__ == "__main__":
    run_etl()
