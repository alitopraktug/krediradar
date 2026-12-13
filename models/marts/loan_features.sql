-- Kredi başına tek satır. Bütün özellikler yalnızca kredi gününden ÖNCEKİ
-- işlemlerden gelir; aynı gün de dahil değildir. Yoksa model geleceği görür.
with onceki_islemler as (
    select
        l.loan_id,
        l.loan_date,
        t.transaction_date,
        t.signed_amount,
        t.balance,
        t.purpose_code
    from {{ ref('stg_loans') }} as l
    inner join {{ ref('stg_transactions') }} as t
        on t.account_id = l.account_id
        and t.transaction_date < l.loan_date
),

-- Her gün sonundaki bakiye ve o bakiyenin kaç gün sürdüğü.
gun_toplami as (
    select loan_id, loan_date, transaction_date as gun, sum(signed_amount) as hareket
    from onceki_islemler
    group by all
),

gun_sonu as (
    select
        loan_id,
        loan_date,
        gun,
        sum(hareket) over (partition by loan_id order by gun) as bakiye,
        coalesce(lead(gun) over (partition by loan_id order by gun), loan_date) as sonraki_gun
    from gun_toplami
),

son_90_gun as (
    select
        loan_id,
        -- 90 günden önce başlayıp dönemin içine taşan bakiye de sayılır.
        min(bakiye) filter (sonraki_gun > loan_date - 90) as min_balance_90d,
        -- Uzun süren bakiye ortalamada daha çok yer tutar. Hiç hareket yoksa son bakiye.
        coalesce(
            sum(bakiye * (sonraki_gun - gun)) filter (gun >= loan_date - 90)
                / nullif(sum(sonraki_gun - gun) filter (gun >= loan_date - 90), 0),
            max_by(bakiye, gun)
        ) as avg_balance_90d
    from gun_sonu
    group by loan_id
),

ozet as (
    select
        loan_id,
        count(*)     as txn_count_before,
        avg(balance) as avg_balance_before,
        min(balance) as min_balance_before,
        -- Aynı gündeki işlemlerin sırası veride yok, trans_id de doğru sırayı vermiyor.
        -- Hesaplar sıfırdan başladığı için son bakiye, bütün hareketlerin toplamıdır.
        sum(signed_amount) as last_balance_before,
        count(*) filter (purpose_code = 'SANKC. UROK') as overdraft_interest_count,
        count(*) filter (
            purpose_code = 'SANKC. UROK' and transaction_date >= loan_date - interval 90 day
        ) as overdraft_interest_90d,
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
    coalesce(o.overdraft_interest_90d, 0) as overdraft_interest_90d,
    s.min_balance_90d,
    s.avg_balance_90d,
    coalesce(o.monthly_inflow_90d, 0)  as monthly_inflow_90d,
    coalesce(o.monthly_outflow_90d, 0) as monthly_outflow_90d,
    l.monthly_payment / nullif(o.monthly_inflow_90d, 0) as payment_to_inflow,
    -- Hesaptaki para kaç taksiti karşılar?
    o.last_balance_before / l.monthly_payment as balance_to_payment,
    s.min_balance_90d / l.monthly_payment as min_balance_90d_to_payment
from {{ ref('stg_loans') }} as l
inner join {{ ref('dim_accounts') }} as a using (account_id)
left join ozet as o using (loan_id)
left join son_90_gun as s using (loan_id)
