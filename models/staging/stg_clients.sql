-- birth_number YYMMDD biçimindedir; kadınlarda aya 50 eklenmiştir.
with parcalar as (
    select
        cast(client_id as integer)                as client_id,
        cast(district_id as integer)              as district_id,
        1900 + cast(birth_number[1:2] as integer) as dogum_yili,
        cast(birth_number[3:4] as integer)        as kodlu_ay,
        cast(birth_number[5:6] as integer)        as dogum_gunu
    from {{ source('raw', 'client') }}
)

select
    client_id,
    make_date(dogum_yili, if(kodlu_ay > 50, kodlu_ay - 50, kodlu_ay), dogum_gunu) as birth_date,
    if(kodlu_ay > 50, 'F', 'M') as gender,
    district_id
from parcalar
