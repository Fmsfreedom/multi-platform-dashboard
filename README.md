# 多平台店铺数据统一分析（现代数据栈开源方案）

> 一套完整的**现代数据栈（Modern Data Stack）开源方案**，将 1688 / 抖音 / 拼多多 / 淘宝 四平台的订单数据，经 **Airbyte（抽取）→ PostgreSQL（数据仓库）→ dbt（转换）→ Superset（可视化）**，实现统一建模与跨平台分析，由 **Airflow** 编排调度。

## ⚠️ 数据说明（重要）

本项目数据为**随机生成的模拟数据**，原因如下：

- 真实项目对接公司店铺后台 API，涉及**真实交易数据与商业机密**，不便公开；
- 项目保留各平台真实 API 的**字段命名与数据结构差异**（淘宝 `tid/price/num/payment`、拼多多 `order_sn/goods_price/goods_count/order_amount`、1688 驼峰命名），用于还原「异构多源数据统一」这一核心难点。

## 整体架构

```mermaid
graph LR
    subgraph 数据源
        A1[淘宝 API] 
        A2[拼多多 API]
        A3[抖音 API]
        A4[1688 API]
    end
    A1 --> B[Airbyte<br/>数据抽取 EL]
    A2 --> B
    A3 --> B
    A4 --> B
    B --> C[(PostgreSQL<br/>数据仓库)]
    C --> D[dbt<br/>转换 T<br/>raw→staging→marts]
    D --> C
    C --> E[Superset<br/>BI 可视化]
    F[Airflow<br/>编排调度] -.-> B
    F -.-> D
```

**分层职责**：

| 组件 | 职责 | 落地方式 |
|------|------|----------|
| **Airbyte** | 数据抽取（EL）：各平台 API → Postgres raw 层 | `airbyte/` 配置（source + destination） |
| **PostgreSQL** | 数据仓库：raw 层存储 | `warehouse/schema_postgres.sql`（✅ 已实测） |
| **dbt** | 数据转换（T）：raw → staging → marts 分层建模 | `dbt/` 项目（✅ SQL 逻辑已实测） |
| **Airflow** | 编排调度：Airbyte sync → dbt run | `dags/modern_stack_dag.py` |
| **Superset** | BI 可视化：消费 marts 层模型 | `superset/` 配置 |

## 数据仓库分层（Medallion 架构）

```
public.fact_orders          raw 层（Airbyte 抽取，异构字段已统一）
        ↓ dbt staging
analytics.stg_orders        staging 层（清洗、类型标准化）
        ↓ dbt marts
analytics.platform_daily_gmv    marts 层（平台日粒度 GMV）
analytics.product_gmv           marts 层（商品/SKU 粒度 GMV）
analytics.buyer_analysis        marts 层（买家复购 + 跨平台去重）
```

## 技术栈

- **Airbyte**：数据集成（EL）
- **PostgreSQL 15**：数据仓库
- **dbt**（dbt-core + dbt-postgres）：数据转换
- **Apache Airflow**：编排调度
- **Superset**：BI 可视化
- **Python / pandas / Plotly**：本地轻量替代方案（免部署快速跑通）

## 核心分析维度

| 维度 | 指标 |
|------|------|
| 跨平台总览 | 各平台 GMV / 订单量 / 客单价 / 件数 |
| 商品分析 | 商品维度与 SKU 粒度 GMV 拆解（TOP 商品 / TOP SKU） |
| 用户分析 | 复购率、跨平台用户去重（同一买家多平台识别） |
| 内容分析 | 抖音订单来源（直播 / 短视频 / 商品卡 / 搜索） |

## 快速开始

### 本地轻量版（免 Docker，SQLite）

```bash
pip install -r requirements.txt
python etl.py                   # 抽取 → 统一 → 写入 SQLite warehouse.db
python analysis.py              # 跨平台指标 + SKU + 复购 + 去重
python interactive_dashboard.py # Plotly 交互式看板
```

### PostgreSQL 数据仓库（Docker，已实测）

```bash
docker run -d --name warehouse-pg-test \
  -e POSTGRES_USER=analytics -e POSTGRES_PASSWORD=analytics -e POSTGRES_DB=warehouse \
  -p 5433:5432 \
  -v "$(pwd)/warehouse/schema_postgres.sql:/docker-entrypoint-initdb.d/01_schema.sql" \
  postgres:15
python postgres_etl.py          # 写入 PostgreSQL（13367 笔订单实测）
```

### 全栈部署（需 16GB+ 内存）

```bash
docker compose --profile core up -d       # Postgres 数据仓库
docker compose --profile airflow up -d    # + Airflow 编排
docker compose --profile airbyte up -d    # + Airbyte 抽取
docker compose --profile superset up -d   # + Superset 可视化
```

## 验证状态（诚实声明）

| 组件 | 状态 |
|------|------|
| PostgreSQL 数据仓库 | ✅ 本机 Docker 实测（建表 + ETL 写入 13367 笔 + SQL 查询） |
| dbt 建模 SQL | ✅ 本机 PostgreSQL 实测（staging/marts 分层 + 聚合结果正确） |
| dbt CLI | ⚠️ 本机沙箱环境安装受限（namespace 包覆盖），生产环境 `dbt run` 执行 |
| Airbyte / Airflow / Superset | 📝 提供完整容器化配置 + 文档，需生产环境部署 |

## 目录结构

```
multi-platform-dashboard/
├── warehouse/
│   ├── schema.sql              # 数据仓库建表（SQLite 版）
│   └── schema_postgres.sql     # 数据仓库建表（PostgreSQL 版）
├── airbyte/
│   ├── README.md               # Airbyte 集成说明
│   ├── sources/                # 各平台 source 配置
│   └── destinations/postgres.json
├── dbt/
│   ├── dbt_project.yml
│   ├── profiles.yml
│   └── models/
│       ├── staging/            # raw → staging
│       └── marts/              # 业务聚合模型
├── dags/
│   ├── modern_stack_dag.py     # Airflow 编排（Airbyte → dbt）
│   └── etl_dag.py              # 简易 ETL 调度
├── superset/README.md          # Superset 连接 + 看板说明
├── api_clients/platform_clients.py  # 四平台模拟 API（异构字段 + 鉴权 + 限流）
├── etl.py                      # ETL（SQLite）
├── postgres_etl.py             # ETL（PostgreSQL）
├── analysis.py                 # 跨平台指标分析
├── interactive_dashboard.py    # Plotly 交互式看板
├── docker-compose.yml          # 全栈 Docker 编排（profile 分层）
└── requirements.txt
```

## 可扩展方向

- 接入真实开放平台 API（`api_clients` 已内置签名 + 限流框架，填入 app_key/secret 即可）
- Airbyte 自定义 connector（参考 `api_clients` 的字段映射与签名实现）
- 增加跨平台用户统一 ID（手机号归一化）做用户画像
- 数据质量测试（dbt test / Great Expectations）
