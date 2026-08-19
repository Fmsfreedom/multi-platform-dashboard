-- ============================================================
-- 本地数据仓库建表脚本（星型模型简化版）
-- 说明：真实环境使用 PostgreSQL/MySQL 作为数据仓库存储，
--       本项目用 SQLite 落地以方便演示，schema 设计保持一致。
-- ============================================================

-- 维度表：平台维度
CREATE TABLE IF NOT EXISTS dim_platform (
    platform_code TEXT PRIMARY KEY,   -- 平台编码：taobao / pdd / douyin / 1688
    platform_name TEXT                -- 平台名称：淘宝 / 拼多多 / 抖音 / 1688
);

-- 维度表：商品维度
CREATE TABLE IF NOT EXISTS dim_product (
    product_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    platform_code TEXT,
    product_name  TEXT,
    category      TEXT                -- 品类
);

-- 事实表：订单事实（统一后的标准字段）
CREATE TABLE IF NOT EXISTS fact_orders (
    platform_code TEXT,               -- 平台编码（统一维度）
    order_no      TEXT,               -- 原平台订单号
    product_name  TEXT,               -- 商品名（统一字段）
    sku_id        TEXT,               -- SKU 标识（统一字段，用于 SKU 粒度分析）
    buyer_id      TEXT,               -- 买家标识（统一字段，脱敏，用于跨平台去重）
    unit_price    REAL,               -- 单价（统一为人民币元）
    quantity      INTEGER,            -- 数量
    gmv           REAL,               -- 成交金额（统一为人民币元）
    order_time    TEXT,               -- 下单时间（统一为 ISO 格式）
    source        TEXT,               -- 来源（如抖音直播/短视频；其余平台为平台名）
    etl_time      TEXT                -- ETL 加载时间（用于增量更新追踪）
);

-- 索引：加速按平台 / 买家 / SKU / 时间的聚合查询
CREATE INDEX IF NOT EXISTS idx_orders_platform ON fact_orders(platform_code);
CREATE INDEX IF NOT EXISTS idx_orders_buyer    ON fact_orders(buyer_id);
CREATE INDEX IF NOT EXISTS idx_orders_sku      ON fact_orders(sku_id);
CREATE INDEX IF NOT EXISTS idx_orders_time     ON fact_orders(order_time);
