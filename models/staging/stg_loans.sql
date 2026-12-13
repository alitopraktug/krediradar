-- A: bitti, ödendi       B: bitti, ödenmedi
-- C: sürüyor, sorunsuz   D: sürüyor, borçlu
select
    cast(loan_id as integer)         as loan_id,
    cast(account_id as integer)      as account_id,
    cast(strptime('19' || date, '%Y%m%d') as date) as loan_date,
    cast(amount as decimal(12, 2))   as amount,
    cast(duration as integer)        as duration_months,
    cast(payments as decimal(12, 2)) as monthly_payment,
    status,
    status in ('B', 'D') as is_bad,
    status in ('A', 'B') as is_finished
from {{ source('raw', 'loan') }}
