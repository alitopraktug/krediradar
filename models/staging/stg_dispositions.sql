-- Hangi müşteri hangi hesabı kullanabiliyor? Krediyi yalnızca OWNER isteyebilir.
select
    cast(disp_id as integer)    as disposition_id,
    cast(client_id as integer)  as client_id,
    cast(account_id as integer) as account_id,
    case type
        when 'OWNER'     then 'owner'
        when 'DISPONENT' then 'user'
    end as relation_type
from {{ source('raw', 'disp') }}
