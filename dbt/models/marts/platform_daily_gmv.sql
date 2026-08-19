-- marts 层：平台日粒度 GMV 聚合
with orders as (
    select * from {{ ref('stg_orders') }}
),

daily as (
    select
        platform_code,
        date_trunc('day', order_time)::date as order_date,
        count(distinct order_no)             as order_count,
        count(distinct buyer_id)             as buyer_count,
        sum(gmv)                             as gmv,
        sum(quantity)                        as quantity
    from orders
    group by 1, 2
)

select * from daily
