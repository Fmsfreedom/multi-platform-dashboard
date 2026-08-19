-- marts 层：商品 / SKU 粒度 GMV 拆解
with orders as (
    select * from {{ ref('stg_orders') }}
)

select
    platform_code,
    product_name,
    sku_id,
    count(distinct order_no) as order_count,
    sum(gmv)                 as gmv,
    sum(quantity)            as quantity,
    round(sum(gmv) / nullif(count(distinct order_no), 0), 2) as avg_order_value
from orders
group by 1, 2, 3
