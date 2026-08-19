-- marts 层：买家分析（复购 + 跨平台去重）
with orders as (
    select * from {{ ref('stg_orders') }}
),

buyer_stats as (
    select
        buyer_id,
        count(distinct platform_code) as platform_count,
        count(distinct order_no)      as order_count,
        sum(gmv)                      as total_gmv
    from orders
    group by 1
)

select
    buyer_id,
    platform_count,
    order_count,
    total_gmv,
    case when platform_count >= 2 then true else false end as is_cross_platform,
    case when order_count >= 2 then true else false end     as is_repurchase
from buyer_stats
