-- Hesap başına tek satır. Birden çok kullanıcısı olan hesaplar önce gruplanır,
-- yoksa join satırları çoğaltır.
with kullanicilar as (
    select
        account_id,
        max(client_id) filter (relation_type = 'owner') as owner_client_id,
        count(*) as client_count
    from {{ ref('stg_dispositions') }}
    group by account_id
)

select
    a.account_id,
    a.district_id,
    a.opened_date,
    a.statement_frequency,
    k.owner_client_id,
    coalesce(k.client_count, 0) as client_count
from {{ ref('stg_accounts') }} as a
left join kullanicilar as k using (account_id)
