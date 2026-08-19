# dbt 数据转换层

## 作用

dbt 负责**数据转换（ELT 的 T）**：在 PostgreSQL 数据仓库内，用 SQL 做分层建模 —— **raw → staging → marts**，产出可供分析/BI 消费的标准数据模型。

## 分层设计

```
public.fact_orders（raw 层，Airbyte/ETL 抽取的原始数据）
   ↓  staging：清洗、类型标准化
analytics.stg_orders（视图）
   ↓  marts：业务聚合
analytics.platform_daily_gmv（平台日粒度 GMV）
analytics.product_gmv（商品/SKU 粒度 GMV）
analytics.buyer_analysis（买家复购 + 跨平台去重）
```

## 模型清单

| 模型 | 层 | 说明 |
|------|----|------|
| `staging/stg_orders.sql` | staging | 清洗 + `order_time`/`etl_time` 类型标准化 + 剔除异常 |
| `marts/platform_daily_gmv.sql` | marts | 平台日粒度：订单数/买家数/GMV/件数 |
| `marts/product_gmv.sql` | marts | 商品/SKU 粒度：GMV 拆解 + 客单价 |
| `marts/buyer_analysis.sql` | marts | 买家复购 + 跨平台去重标记 |

## 运行方式

```bash
dbt run --project-dir dbt --profiles-dir dbt
dbt test --project-dir dbt --profiles-dir dbt
```

## 验证状态

- ✅ **建模 SQL 逻辑已在 PostgreSQL 实测通过**（staging 视图 + marts 表 + 聚合结果正确，等价 SQL 见下方）；
- ⚠️ 本机沙箱环境因 dbt 为 namespace 包（多子包共享目录，安装需覆盖文件）触发沙箱删除拦截，dbt CLI 未能在本机安装，需在**非沙箱环境 / 生产机器**执行 `dbt run`（`docker compose --profile airflow up` 中的 Airflow worker 已内置 dbt）。

### 等价 SQL 验证（已实测）

```sql
-- staging 层
CREATE VIEW analytics.stg_orders AS
SELECT platform_code, order_no, product_name, sku_id, buyer_id,
       unit_price, quantity, gmv,
       order_time::timestamp AS order_time,
       source AS order_source,
       etl_time::timestamp AS etl_time
FROM public.fact_orders WHERE gmv > 0;

-- marts 层
CREATE TABLE analytics.platform_daily_gmv AS
SELECT platform_code, date_trunc('day', order_time)::date AS order_date,
       count(distinct order_no) AS order_count,
       count(distinct buyer_id) AS buyer_count,
       sum(gmv) AS gmv, sum(quantity) AS quantity
FROM analytics.stg_orders GROUP BY 1, 2;
```
