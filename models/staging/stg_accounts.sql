-- Ham tabloda her kolon metindir. Burada ad, tip ve değerler düzeltilir.
select
    cast(account_id as integer)  as account_id,
    cast(district_id as integer) as district_id,
    -- YYMMDD biçiminde; bütün veri 1900'lerden olduğu için yüzyılı biz ekliyoruz.
    cast(strptime('19' || date, '%Y%m%d') as date) as opened_date,
    case frequency
        when 'POPLATEK MESICNE'   then 'monthly'
        when 'POPLATEK TYDNE'     then 'weekly'
        when 'POPLATEK PO OBRATU' then 'after_transaction'
    end as statement_frequency
from {{ source('raw', 'account') }}
