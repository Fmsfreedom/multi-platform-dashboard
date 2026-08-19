# Airbyte 数据集成配置

## 作用

Airbyte 负责**数据抽取（ELT 的 E+L）**：从各电商平台开放平台 API 抽取订单数据，落地到 PostgreSQL 数据仓库的 **raw 层**（`public.fact_orders`）。

## 架构位置

```
各平台 API（淘宝/拼多多/抖音/1688）
   ↓  Airbyte Source（自定义 connector，含签名 + 分页 + 限流）
Airbyte 平台
   ↓  Airbyte Destination（PostgreSQL）
Postgres raw 层（public.fact_orders）
   ↓  dbt（raw → staging → marts）
```

## Source 配置（各平台 API）

真实环境需在各平台开放平台申请 app_key / app_secret，Airbyte 中配置自定义 source：

| 平台 | 开放平台 | Source 类型 | 鉴权 |
|------|----------|------------|------|
| 淘宝 | 淘宝开放平台 TOP | Custom HTTP API | MD5 签名 |
| 拼多多 | 拼多多开放平台 | Custom HTTP API | MD5 签名 |
| 抖音 | 抖店开放平台 | Custom HTTP API | HMAC-SHA256 签名 |
| 1688 | 1688 开放平台 | Custom HTTP API | HMAC-SHA256 签名 |

> 本项目的 `api_clients/platform_clients.py` 已内置各平台的**字段结构、签名算法（MD5/HMAC-SHA256）与限流逻辑**，可作为 Airbyte 自定义 connector 的实现参考。

## Destination 配置（PostgreSQL）

见 `destinations/postgres.json`，将各平台数据统一写入 `public` schema。

## 同步策略

- **增量同步**：按 `order_time` 游标（cursor）增量拉取，避免全量重复抽取；
- **调度**：由 Airflow 通过 Airbyte API 触发（见 `dags/modern_stack_dag.py`）。

## 部署说明

Airbyte 为独立平台（含 server + worker + db + webapp），镜像约 1.5GB，建议在 **16GB+ 内存** 的机器运行。本地 8GB 环境仅做 Postgres + dbt 实测，Airbyte 提供配置 + 文档。
