-- Hesabın aylık net para akışı ve bir önceki kayıtlı aya göre değişimi.
with aylik as (
    select
        account_id,
        cast(date_trunc('month', transaction_date) as date) as month,
        sum(signed_amount) as net_flow
    from {{ ref('stg_transactions') }}
    group by all
)

select
    account_id,
    month,
    net_flow,
    net_flow - lag(net_flow) over (partition by account_id order by month) as change_from_previous
from aylik
