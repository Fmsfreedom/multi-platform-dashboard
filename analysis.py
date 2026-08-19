"""
跨平台销售分析 —— 从数据仓库读取统一数据，做跨平台对比

数据仓库统一后，可以用同一套 SQL / pandas 逻辑分析所有平台，
这正是「数据统一」的价值所在：口径一致、可横向对比。
"""
import sqlite3

import pandas as pd


def load(db_path="warehouse.db"):
    conn = sqlite3.connect(db_path)
    df = pd.read_sql("SELECT * FROM fact_orders", conn, parse_dates=["order_time"])
    conn.close()
    return df


def platform_overview(df):
    """各平台核心指标总览"""
    stats = (
        df.groupby("platform_code")
        .agg(
            订单数=("order_no", "count"),
            成交额GMV=("gmv", "sum"),
            平均客单价=("gmv", "mean"),
            总件数=("quantity", "sum"),
        )
        .round(2)
        .sort_values("成交额GMV", ascending=False)
    )
    return stats


def monthly_gmv(df):
    """月度 GMV 趋势"""
    df = df.copy()
    df["month"] = df["order_time"].dt.to_period("M").astype(str)
    return df.groupby("month")["gmv"].sum()


def top_products(df, n=3):
    """各平台热销商品 TOP n（按成交额，分平台展示）"""
    return (
        df.groupby(["platform_code", "product_name"])["gmv"]
        .sum()
        .reset_index()
        .sort_values(["platform_code", "gmv"], ascending=[True, False])
        .groupby("platform_code")
        .head(n)
    )


def douyin_source(df):
    """抖音订单来源分布（直播/短视频/商品卡/搜索）"""
    d = df[df["platform_code"] == "douyin"]
    return d.groupby("source")["order_no"].count()


def repurchase_rate(df):
    """复购率：下单 ≥2 次的买家占比（跨平台统计）"""
    buyer_orders = df.groupby("buyer_id")["order_no"].nunique()
    repeat_buyers = int((buyer_orders >= 2).sum())
    total_buyers = int(len(buyer_orders))
    return repeat_buyers, total_buyers


def cross_platform_dedup(df):
    """跨平台用户去重：同一买家在多个平台下单的情况"""
    buyer_platforms = df.groupby("buyer_id")["platform_code"].nunique()
    total_buyers = int(len(buyer_platforms))
    cross_buyers = int((buyer_platforms >= 2).sum())
    return total_buyers, cross_buyers


def sku_analysis(df, n=10):
    """SKU 粒度 GMV 拆解：TOP SKU"""
    return (
        df.groupby(["platform_code", "sku_id"])
        .agg(GMV=("gmv", "sum"), 销量=("quantity", "sum"))
        .reset_index()
        .sort_values("GMV", ascending=False)
        .head(n)
    )


def run_analysis(db_path="warehouse.db"):
    df = load(db_path)

    print("=" * 56)
    print("跨平台销售总览（数据仓库统一口径）")
    print("=" * 56)
    overview = platform_overview(df)
    print(overview.to_string())

    print("\n总成交额 GMV：¥{0:,.2f}".format(df["gmv"].sum()))
    print("总订单数：{0:,}".format(len(df)))
    print("整体客单价：¥{0:,.2f}".format(df["gmv"].mean()))

    print("\n各平台热销商品 TOP 3：")
    print(top_products(df).to_string(index=False))

    print("\n抖音订单来源分布：")
    print(douyin_source(df).to_string())

    repeat, total = repurchase_rate(df)
    print("\n复购率分析：")
    print(f"    复购买家 {repeat} / 总买家 {total}，复购率 {repeat / total * 100:.2f}%")

    total_b, cross_b = cross_platform_dedup(df)
    print("\n跨平台用户去重：")
    print(f"    唯一买家 {total_b}，跨平台买家 {cross_b}，跨平台占比 {cross_b / total_b * 100:.2f}%")

    print("\nSKU 粒度 GMV TOP 10：")
    print(sku_analysis(df).to_string(index=False))

    return df


if __name__ == "__main__":
    run_analysis()
