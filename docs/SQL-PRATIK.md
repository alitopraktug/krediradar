# SQL pratiği

Sorular projenin kendi tablolarından. Önce çözümü kapatıp kendin yaz, sonra karşılaştır. Çalıştırmak için:

```powershell
.venv\Scripts\python -c "import duckdb; print(duckdb.connect('data/banka.duckdb', read_only=True).sql(open('sorgu.sql', encoding='utf-8').read()))"
```

## 1. Duruma göre kredi sayısı (GROUP BY)
Her durumda kaç kredi var, ortalama tutar ne?

```sql
select status, count(*) as loans, round(avg(amount)) as avg_amount
from main_staging.stg_loans
group by status
order by status;
```

## 2. Koşullu oran (CASE)
Yıllara göre sorunlu kredi oranı nedir?

```sql
select
    year(loan_date) as loan_year,
    count(*) as loans,
    round(100.0 * sum(case when is_bad then 1 else 0 end) / count(*), 1) as bad_percent
from main_staging.stg_loans
group by year(loan_date)
order by loan_year;
```

**Dikkat:** 1998'in düşük oranı iyi haber değil; o kredilerin sonucu henüz belli değildi.

## 3. Kredisi olmayan hesaplar (LEFT JOIN)
Kaç hesabın hiç kredisi yok?

```sql
select count(*) as accounts_without_loan
from main_staging.stg_accounts as a
left join main_staging.stg_loans as l on l.account_id = a.account_id
where l.loan_id is null;
```

**Tuzak:** `where` yerine `on` içine yazılan koşul satırı elemez, yalnızca eşleşmeyi değiştirir.

## 4. Çoğalan satırlar (JOIN tuzağı)
Bu iki sayı neden farklı?

```sql
select count(*) as joined_rows, count(distinct a.account_id) as accounts
from main_staging.stg_accounts as a
join main_staging.stg_dispositions as d on d.account_id = a.account_id;
```

**Cevap:** 869 hesabın ikinci bir kullanıcısı var. Join her kullanıcı için hesabı tekrar yazar.

## 5. Grup koşulu (HAVING)
500'den fazla işlemi olan kaç hesap var?

```sql
select count(*) as busy_accounts
from (
    select account_id
    from main_staging.stg_transactions
    group by account_id
    having count(*) > 500
) as t;
```

`where` gruplamadan önce satırları, `having` gruplamadan sonra grupları eler.

## 6. Her hesabın son işlemi (ROW_NUMBER)

```sql
with sirali as (
    select
        account_id, transaction_date, balance,
        row_number() over (
            partition by account_id
            order by transaction_date desc, trans_id desc
        ) as sira
    from main_staging.stg_transactions
)
select account_id, transaction_date, balance
from sirali
where sira = 1
order by account_id
limit 5;
```

**Dikkat:** Aynı gün birkaç işlem varsa `trans_id` gerçek sırayı göstermeyebilir. Bu yüzden projede son bakiye, hareketlerin toplamından bulunur.

`row_number` eşitlikte de tek satır verir. `rank` eşitlere aynı sırayı verip sonrakini atlar, `dense_rank` atlamaz.

## 7. Bir önceki aya göre değişim (LAG)
Net akışı bir önceki aya göre en çok düşen 5 hesap-ay hangisi?

```sql
with degisim as (
    select
        account_id, month, net_flow,
        net_flow - lag(net_flow) over (partition by account_id order by month) as fark
    from main_marts.monthly_cash_flow
)
select * from degisim
where fark is not null
order by fark
limit 5;
```

## 8. Biriken toplam (SUM OVER)
1 numaralı hesabın ay ay biriken net akışı nedir?

```sql
select
    month, net_flow,
    sum(net_flow) over (order by month rows unbounded preceding) as running_total
from main_marts.monthly_cash_flow
where account_id = 1
order by month
limit 6;
```

## 9. Her bölgede en hacimli 3 hesap

```sql
with hacim as (
    select d.A3 as region, t.account_id, sum(abs(t.signed_amount)) as volume
    from main_staging.stg_transactions as t
    join main_staging.stg_accounts as a on a.account_id = t.account_id
    join raw.district as d on cast(d.A1 as integer) = a.district_id
    group by d.A3, t.account_id
),
sirali as (
    select *, row_number() over (partition by region order by volume desc) as sira
    from hacim
)
select region, account_id, round(volume) as volume
from sirali
where sira <= 3
order by region, sira;
```

## 10. Eksi bakiyenin krediyle ilişkisi
Krediden önce bakiyesi eksiye düşenlerde sorunlu oranı nedir?

```sql
select
    min_balance_before < 0 as went_negative,
    count(*) as loans,
    sum(case when is_bad then 1 else 0 end) as bad
from main_marts.loan_features
where loan_date < date '1998-01-01'
group by min_balance_before < 0;
```

## Mülakatta sık sorulanlar
- **`count(*)` ile `count(kolon)` farkı:** İkincisi `null` satırları saymaz.
- **`null = null`:** Doğru değil, bilinmez. `is null` kullanılır.
- **`union` ile `union all` farkı:** `union` tekrar edenleri siler, bu yüzden daha yavaştır.
- **Çalışma sırası:** from/join, where, group by, having, select, order by, limit.
