"""
多平台交互式看板（Plotly）

生成交互式 HTML 看板，替代 Tableau / Power BI：
支持悬停查看数值、图例筛选、缩放、平台下拉切换等交互。
浏览器打开 output/dashboard.html 即可交互查看。
"""
import os
import sqlite3

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

PLATFORM_NAMES = {"taobao": "淘宝", "pdd": "拼多多", "douyin": "抖音", "1688": "1688"}
PLATFORM_COLORS = {"淘宝": "#ff6a00", "拼多多": "#e02e24", "抖音": "#161823", "1688": "#ff9a00"}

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

    # ---- KPI ----
    total_gmv = df["gmv"].sum()
    total_orders = len(df)
    repeat_rate = (df.groupby("buyer_id")["order_no"].nunique() >= 2).mean() * 100
    cross_rate = (df.groupby("buyer_id")["platform_code"].nunique() >= 2).mean() * 100

    # ---- 预计算 ----
    platform_gmv = df.groupby("platform_name")["gmv"].sum().sort_values(ascending=False)
    platform_orders = df.groupby("platform_name")["order_no"].count()
    monthly = df.groupby("month")["gmv"].sum()
    repurchase_by_platform = (
        df.groupby("platform_name")
        .apply(lambda g: (g.groupby("buyer_id")["order_no"].nunique() >= 2).mean() * 100, include_groups=False)
    )

    fig = make_subplots(
        rows=3,
        cols=2,
        specs=[
            [{"type": "bar"}, {"type": "pie"}],
            [{"type": "scatter"}, {"type": "bar"}],
            [{"type": "bar", "colspan": 2}, None],
        ],
        subplot_titles=("各平台成交额 GMV（万元）", "各平台订单量占比", "月度 GMV 趋势", "各平台复购率（%）", "SKU 粒度 GMV TOP8（下拉切换平台）"),
        row_heights=[0.33, 0.33, 0.34],
    )

    # 1. 各平台 GMV
    fig.add_trace(
        go.Bar(x=platform_gmv.index, y=platform_gmv.values / 10000, marker_color=[PLATFORM_COLORS[k] for k in platform_gmv.index], name="GMV(万)"),
        row=1, col=1,
    )

    # 2. 订单量占比
    fig.add_trace(go.Pie(labels=platform_orders.index, values=platform_orders.values, name="订单量"), row=1, col=2)

    # 3. 月度 GMV 趋势
    fig.add_trace(go.Scatter(x=monthly.index, y=monthly.values / 10000, mode="lines+markers", name="GMV(万)"), row=2, col=1)

    # 4. 各平台复购率
    fig.add_trace(
        go.Bar(x=repurchase_by_platform.index, y=repurchase_by_platform.values, marker_color=[PLATFORM_COLORS.get(k, "#378add") for k in repurchase_by_platform.index], name="复购率%"),
        row=2, col=2,
    )

    # 5. SKU 粒度 TOP（默认淘宝，下拉切换平台）
    sku_traces = {}
    for p in PLATFORM_NAMES:
        sku_top = df[df["platform_code"] == p].groupby("sku_id")["gmv"].sum().sort_values(ascending=False).head(8)
        sku_traces[p] = sku_top
    default_sku = sku_traces["taobao"]
    fig.add_trace(go.Bar(x=default_sku.index, y=default_sku.values / 10000, name="SKU GMV(万)"), row=3, col=1)

    buttons = []
    for p, name in PLATFORM_NAMES.items():
        s = sku_traces[p]
        buttons.append(
            dict(
                label=name,
                method="restyle",
                args=[{"x": [s.index], "y": [s.values / 10000]}],
            )
        )
    fig.update_layout(
        updatemenus=[
            dict(
                buttons=buttons,
                direction="down",
                x=1.0,
                y=0.5,
                showactive=True,
                bgcolor="#ffffff",
                bordercolor="#cccccc",
            )
        ]
    )

    fig.update_layout(
        title=f"多平台店铺数据统一看板 ｜ 总GMV ¥{total_gmv:,.0f} · 订单 {total_orders:,} · 复购率 {repeat_rate:.1f}% · 跨平台买家占比 {cross_rate:.1f}%",
        height=900,
        showlegend=False,
    )

    fig.write_html("output/dashboard.html")
    print("交互式看板已生成：output/dashboard.html")


if __name__ == "__main__":
    main()
