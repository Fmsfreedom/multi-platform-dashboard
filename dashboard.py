"""
多平台数据统一可视化 Dashboard

从本地数据仓库读取统一后的订单数据，生成 2x3 子图的综合仪表盘，
支持跨平台横向对比。
"""
import os
import sqlite3

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

PLATFORM_NAMES = {"taobao": "淘宝", "pdd": "拼多多", "douyin": "抖音", "1688": "1688"}
PLATFORM_COLORS = {"taobao": "#ff6a00", "pdd": "#e02e24", "douyin": "#161823", "1688": "#ff9a00"}

os.makedirs("output", exist_ok=True)


def load(db_path="warehouse.db"):
    conn = sqlite3.connect(db_path)
    df = pd.read_sql("SELECT * FROM fact_orders", conn, parse_dates=["order_time"])
    conn.close()
    return df


def main(db_path="warehouse.db"):
    df = load(db_path)
    df["platform_name"] = df["platform_code"].map(PLATFORM_NAMES)
    df["month"] = df["order_time"].dt.to_period("M").astype(str)

    # ---- 预计算 ----
    platform_gmv = df.groupby("platform_name")["gmv"].sum().sort_values(ascending=False)
    platform_orders = df.groupby("platform_name")["order_no"].count()
    monthly = df.groupby("month")["gmv"].sum()
    top_products = (
        df.groupby(["platform_name", "product_name"])["gmv"]
        .sum()
        .reset_index()
        .sort_values(["platform_name", "gmv"], ascending=[True, False])
        .groupby("platform_name")
        .head(3)
    )
    douyin_source = df[df["platform_code"] == "douyin"].groupby("source")["order_no"].count()

    # 客单价 vs 件数（平台定位）
    scatter = df.groupby("platform_name").agg(
        客单价=("gmv", "mean"), 平均件数=("quantity", "mean"), 订单数=("order_no", "count")
    )

    # ---- 2x3 仪表盘 ----
    fig, axes = plt.subplots(2, 3, figsize=(18, 10))
    fig.suptitle("多平台店铺数据统一 Dashboard（1688 / 抖音 / 拼多多 / 淘宝）", fontsize=16, fontweight="bold")

    # 1. 各平台成交额对比
    ax = axes[0, 0]
    color_by_name = {"淘宝": "#ff6a00", "拼多多": "#e02e24", "抖音": "#161823", "1688": "#ff9a00"}
    bars = ax.bar(platform_gmv.index, platform_gmv.values / 10000, color=[color_by_name.get(k, "#378add") for k in platform_gmv.index])
    ax.set_title("各平台成交额 GMV（万元）")
    ax.set_ylabel("GMV（万元）")
    for i, v in enumerate(platform_gmv.values / 10000):
        ax.text(i, v + 1, f"{v:,.0f}", ha="center", fontsize=10)

    # 2. 各平台订单量占比
    ax = axes[0, 1]
    ax.pie(platform_orders, labels=platform_orders.index, autopct="%1.1f%%", startangle=90)
    ax.set_title("各平台订单量占比")

    # 3. 月度 GMV 趋势
    ax = axes[0, 2]
    ax.plot(monthly.index, monthly.values / 10000, marker="o", color="#378add", linewidth=2)
    ax.set_title("月度 GMV 趋势（万元）")
    ax.set_ylabel("GMV（万元）")
    ax.tick_params(axis="x", rotation=45)
    ax.grid(alpha=0.3)

    # 4. 平台定位：客单价 vs 平均件数（气泡图）
    ax = axes[1, 0]
    for name, row in scatter.iterrows():
        ax.scatter(
            row["客单价"],
            row["平均件数"],
            s=row["订单数"] / 30,
            alpha=0.6,
            label=name,
        )
    ax.set_xlabel("平均客单价（元）")
    ax.set_ylabel("平均每单件数")
    ax.set_title("平台定位（气泡大小 = 订单量）")
    ax.legend()

    # 5. 各平台热销商品 TOP3
    ax = axes[1, 1]
    labels = [f"{r.platform_name}-{r.product_name}" for r in top_products.itertuples()]
    values = top_products["gmv"].values / 10000
    ax.barh(labels[::-1], values[::-1], color="#639922")
    ax.set_title("各平台热销商品 TOP3（万元）")
    ax.set_xlabel("GMV（万元）")

    # 6. 抖音订单来源分布
    ax = axes[1, 2]
    ax.pie(douyin_source, labels=douyin_source.index, autopct="%1.1f%%", startangle=90)
    ax.set_title("抖音订单来源分布")

    plt.tight_layout()
    plt.savefig("output/dashboard.png", dpi=150, bbox_inches="tight")
    plt.close()

    # ---- 报告 ----
    report = [
        "# 多平台店铺数据统一 Dashboard 报告",
        "",
        "## 数据范围",
        "- 平台：1688 / 抖音 / 拼多多 / 淘宝",
        "- 时间：2024 全年（模拟数据）",
        f"- 总订单：{len(df):,} 笔",
        f"- 总 GMV：¥{df['gmv'].sum():,.2f}",
        "",
        "## 各平台成交额（万元）",
        *[f"- {k}：{v/10000:,.2f}" for k, v in platform_gmv.items()],
        "",
        "## 图表",
        "- output/dashboard.png（2x3 仪表盘）",
    ]
    with open("output/report.md", "w", encoding="utf-8") as f:
        f.write("\n".join(report))

    print("Dashboard 生成完成：output/dashboard.png")
    print("报告生成完成：output/report.md")


if __name__ == "__main__":
    main()
