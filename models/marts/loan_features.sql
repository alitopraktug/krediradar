-- Kredi başına tek satır. Bütün özellikler yalnızca kredi gününden ÖNCEKİ
-- işlemlerden gelir; aynı gün de dahil değildir. Yoksa model geleceği görür.
with onceki_islemler as (
    select
        l.loan_id,
        l.loan_date,
        t.transaction_date,
        t.signed_amount,
        t.balance,
        t.purpose_code,
        -- Aynı gündeki işlemlerin gerçek sırası veride yok; trans_id sırası kabul edildi.
        row_number() over (
            partition by l.loan_id
            order by t.transaction_date desc, t.trans_id desc
        ) as sondan_sira
    from {{ ref('stg_loans') }} as l
    inner join {{ ref('stg_transactions') }} as t
        on t.account_id = l.account_id
        and t.transaction_date < l.loan_date
),

ozet as (
    select
        loan_id,
        count(*)     as txn_count_before,
        avg(balance) as avg_balance_before,
        min(balance) as min_balance_before,
        max(balance) filter (sondan_sira = 1) as last_balance_before,
        count(*) filter (purpose_code = 'SANKC. UROK') as overdraft_interest_count,
        coalesce(sum(signed_amount) filter (
            signed_amount > 0 and transaction_date >= loan_date - interval 90 day
        ), 0) / 3 as monthly_inflow_90d,
        coalesce(-sum(signed_amount) filter (
            signed_amount < 0 and transaction_date >= loan_date - interval 90 day
        ), 0) / 3 as monthly_outflow_90d
    from onceki_islemler
    group by loan_id
)

select
    l.loan_id,
    l.account_id,
    l.loan_date,
    l.status,
    l.is_bad,
    l.is_finished,
    l.amount,
    l.duration_months,
    l.monthly_payment,
    date_diff('day', a.opened_date, l.loan_date) as account_age_days,
    coalesce(o.txn_count_before, 0) as txn_count_before,
    o.avg_balance_before,
    o.min_balance_before,
    o.last_balance_before,
    coalesce(o.overdraft_interest_count, 0) as overdraft_interest_count,
    coalesce(o.monthly_inflow_90d, 0)  as monthly_inflow_90d,
    coalesce(o.monthly_outflow_90d, 0) as monthly_outflow_90d,
    l.monthly_payment / nullif(o.monthly_inflow_90d, 0) as payment_to_inflow
from {{ ref('stg_loans') }} as l
inner join {{ ref('dim_accounts') }} as a using (account_id)
left join ozet as o using (loan_id)
