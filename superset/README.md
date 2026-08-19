# Superset BI 可视化配置

## 作用

Superset 负责**数据可视化（BI 层）**：连接 PostgreSQL 数据仓库，消费 dbt 产出的 marts 层模型，搭建交互式看板。

## 数据源连接

在 Superset 中新建数据库连接（SQLAlchemy URI）：

```
postgresql+psycopg2://analytics:analytics@postgres:5432/warehouse
```

## 可用的数据表（dbt 产出）

| 表 | 说明 | 用途 |
|----|------|------|
| `analytics.platform_daily_gmv` | 平台日粒度 GMV | 趋势、对比 |
| `analytics.product_gmv` | 商品/SKU 粒度 GMV | 商品分析、TOP |
| `analytics.buyer_analysis` | 买家复购 + 跨平台 | 用户洞察 |

## 建议的看板

1. **销售总览看板**：各平台 GMV / 订单量 / 客单价（对应 `platform_daily_gmv`）
2. **商品分析看板**：商品 / SKU TOP、GMV 拆解（对应 `product_gmv`）
3. **用户洞察看板**：复购率、跨平台买家占比（对应 `buyer_analysis`）

> 本项目已内置 Plotly 交互式看板（`interactive_dashboard.py`）作为 Superset 的轻量替代；生产环境可换 Superset 做企业级 BI，消费同一套 dbt 模型，口径完全一致。

## 部署说明

Superset 镜像约 1.5GB + 元数据库（Postgres/MySQL），建议 16GB+ 内存运行。本地 8GB 环境仅做 Postgres + dbt 实测。
