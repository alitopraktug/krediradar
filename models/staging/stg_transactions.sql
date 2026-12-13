-- type kolonunda belgede yazmayan üçüncü bir değer var: VYBER (nakit çekim, 16.666 satır).
-- Para çıkışı olduğu için debit sayılır.
with yonlu as (
    select
        *,
        case
            when type = 'PRIJEM' then 'credit'
            when type in ('VYDAJ', 'VYBER') then 'debit'
        end as direction
    from {{ source('raw', 'trans') }}
)

select
    cast(trans_id as integer)   as trans_id,
    cast(account_id as integer) as account_id,
    cast(strptime('19' || date, '%Y%m%d') as date) as transaction_date,
    direction,
    case direction
        when 'credit' then cast(amount as decimal(12, 2))
        when 'debit'  then -cast(amount as decimal(12, 2))
    end as signed_amount,
    cast(balance as decimal(12, 2)) as balance,
    nullif(trim(k_symbol), '')      as purpose_code
from yonlu
