-- staging 层：清洗 + 类型标准化（raw → staging）
with source as (
    select * from {{ source('raw', 'fact_orders') }}
),

renamed as (
    select
        platform_code,
        order_no,
        product_name,
        sku_id,
        buyer_id,
        unit_price,
        quantity,
        gmv,
        order_time::timestamp   as order_time,
        source                  as order_source,
        etl_time::timestamp     as etl_time
    from source
    where gmv > 0              -- 剔除异常数据
)

select * from renamed
