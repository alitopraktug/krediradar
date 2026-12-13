"""SQL modellerini, ham veriden Python ile ayrıca hesaplanan sonuçlarla karşılaştırır.

Kullanım: python -m krediradar.check
Aynı hata iki ayrı yöntemde birden yapılmadıkça yanlış bir dönüşüm burada görünür.
"""
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

import duckdb

RESMI = {"account": 4500, "client": 5369, "disp": 5369, "orders": 6471,
         "trans": 1056320, "loan": 682, "card": 892, "district": 77}


def gun(s):
    return date(1900 + int(s[:2]), int(s[2:4]), int(s[4:6]))


class Hata(Exception):
    pass


def esit(ad, gelen, beklenen):
    if gelen != beklenen:
        raise Hata(f"{ad}: beklenen {beklenen}, gelen {gelen}")


def yakin(ad, gelen, beklenen):
    if gelen is None or abs(float(gelen) - beklenen) > 0.01:
        raise Hata(f"{ad}: beklenen {beklenen:.2f}, gelen {gelen}")


def satirlar(con, tablo, *kolonlar):
    return con.execute(f"select {', '.join(kolonlar)} from {tablo}").fetchall()


def g1(con):
    sayilar = {t: con.execute(f"select count(*) from raw.{t}").fetchone()[0] for t in RESMI}
    if Path("data/raw/ORNEK").exists():
        return "örnek veri, resmî satır sayıları denenmedi"
    esit("satır sayıları", sayilar, RESMI)


def g2(con):
    esit("satır sayısı", len(satirlar(con, "main_staging.stg_accounts", "account_id")),
         len(satirlar(con, "raw.account", "account_id")))


def g3(con):
    beklenen = {int(i): (int(a), gun(d), float(t), int(s), float(p), st, st in "BD")
                for i, a, d, t, s, p, st in satirlar(
                    con, "raw.loan", "loan_id", "account_id", "date", "amount",
                    "duration", "payments", "status")}
    gelen = satirlar(con, "main_staging.stg_loans", "loan_id", "account_id", "loan_date",
                     "amount", "duration_months", "monthly_payment", "status", "is_bad")
    esit("satır sayısı", len(gelen), len(beklenen))
    for i, a, d, t, s, p, st, kotu in gelen:
        b = beklenen[i]
        esit(f"kredi {i}", (a, d, float(t), s, float(p), st, kotu), b)


def g4(con):
    beklenen = {}
    for i, no, ilce in satirlar(con, "raw.client", "client_id", "birth_number", "district_id"):
        ay = int(no[2:4])
        kadin = ay > 50
        dogum = date(1900 + int(no[:2]), ay - 50 if kadin else ay, int(no[4:6]))
        beklenen[int(i)] = (dogum, "F" if kadin else "M", int(ilce))
    gelen = satirlar(con, "main_staging.stg_clients", "client_id", "birth_date", "gender",
                     "district_id")
    esit("satır sayısı", len(gelen), len(beklenen))
    for i, *deger in gelen:
        esit(f"müşteri {i}", tuple(deger), beklenen[i])


def islemler(con):
    for i, a, d, tip, tutar, bakiye, sembol in satirlar(
            con, "raw.trans", "trans_id", "account_id", "date", "type", "amount", "balance",
            "k_symbol"):
        isaret = 1 if tip == "PRIJEM" else -1
        yield (int(i), int(a), gun(d), isaret * float(tutar), float(bakiye),
               (sembol or "").strip() or None)


def g5(con):
    n = toplam = bos = 0
    for *_, tutar, _bakiye, sembol in islemler(con):
        n += 1
        toplam += tutar
        bos += sembol is None
    t = "main_staging.stg_transactions"
    gn, gt, gb, tarih_yok, kotu_yon = con.execute(
        f"""select count(*), sum(signed_amount), count(*) filter (purpose_code is null),
                   count(*) filter (transaction_date is null),
                   count(*) filter (direction is null or direction not in ('credit','debit')
                       or (direction = 'credit' and signed_amount < 0)
                       or (direction = 'debit' and signed_amount > 0))
            from {t}""").fetchone()
    con.execute(f"select trans_id, account_id, balance from {t} limit 1")
    esit("satır sayısı", gn, n)
    esit("tarihi boş satır", tarih_yok, 0)
    esit("yönü boş veya işareti ters satır (type kolonunda kaç farklı değer var?)", kotu_yon, 0)
    if gt is None or abs(float(gt) - toplam) > 1:
        raise Hata(f"signed_amount toplamı: beklenen {toplam:.2f}, gelen {gt}")
    esit("purpose_code boş satır (yalnızca boşluk olan değerler?)", gb, bos)


def g6(con):
    sahip, kisi = {}, Counter()
    for c, a, tip in satirlar(con, "raw.disp", "client_id", "account_id", "type"):
        kisi[int(a)] += 1
        if tip == "OWNER":
            sahip[int(a)] = int(c)
    gelen = satirlar(con, "main_marts.dim_accounts", "account_id", "owner_client_id",
                     "client_count")
    esit("satır sayısı (hesap başına tek satır)", len(gelen),
         len(satirlar(con, "raw.account", "account_id")))
    for a, c, n in gelen:
        esit(f"hesap {a}", (c, n), (sahip.get(a), kisi[a]))


def g7(con):
    krediler = {int(a): (int(i), gun(d), float(p)) for i, a, d, p in
                satirlar(con, "raw.loan", "loan_id", "account_id", "date", "payments")}
    onceki = defaultdict(list)
    for _, a, d, tutar, bakiye, sembol in islemler(con):
        if a in krediler and d < krediler[a][1]:
            onceki[a].append((d, tutar, bakiye, sembol))
    gelen = {r[0]: r[1:] for r in satirlar(
        con, "main_marts.loan_features", "loan_id", "txn_count_before", "avg_balance_before",
        "min_balance_before", "last_balance_before", "overdraft_interest_count",
        "monthly_inflow_90d", "monthly_outflow_90d", "payment_to_inflow",
        "overdraft_interest_90d", "min_balance_90d", "avg_balance_90d", "balance_to_payment",
        "min_balance_90d_to_payment")}
    esit("satır sayısı (kredi başına tek satır)", len(gelen), len(krediler))
    for a, (i, kredi_gunu, taksit) in krediler.items():
        k = onceki[a]
        sayi, ort, en_az, son, faiz, giren, cikan, oran, faiz90, en_az90, ort90, *oranlar = gelen[i]
        esit(f"kredi {i} txn_count_before", sayi, len(k))
        if k:
            b = [x[2] for x in k]
            # Son gün bankanın yazdığı bakiyelerden biri, SQL'in bulduğu toplama uymalı.
            son_gun = max(x[0] for x in k)
            fark = min(abs(x[2] - float(son)) for x in k if x[0] == son_gun)
            if fark > 5:
                raise Hata(f"kredi {i} last_balance_before: bankanın bakiyesinden {fark:.2f} uzak")
            yakin(f"kredi {i} avg_balance_before", ort, sum(b) / len(b))
            yakin(f"kredi {i} min_balance_before", en_az, min(b))
        esit(f"kredi {i} overdraft_interest_count", faiz, sum(x[3] == "SANKC. UROK" for x in k))
        yeni = [x[1] for x in k if x[0] >= kredi_gunu - timedelta(days=90)]
        gelir = sum(t for t in yeni if t > 0) / 3
        yakin(f"kredi {i} monthly_inflow_90d", giren, gelir)
        yakin(f"kredi {i} monthly_outflow_90d", cikan, -sum(t for t in yeni if t < 0) / 3)
        if gelir:
            yakin(f"kredi {i} payment_to_inflow", oran, taksit / gelir)
        else:
            esit(f"kredi {i} payment_to_inflow", oran, None)
        donem = [kredi_gunu - timedelta(days=n) for n in range(90, 0, -1)]
        esit(f"kredi {i} overdraft_interest_90d", faiz90,
             sum(x[3] == "SANKC. UROK" and x[0] >= donem[0] for x in k))
        if k:
            # SQL bakiyeleri süreyle çarpar; burada her gün tek tek yürünür.
            hareket = defaultdict(float)
            for g, tutar, *_ in k:
                hareket[max(g, donem[0] - timedelta(days=1))] += tutar
            bakiye, gunluk, ortalamada = hareket[donem[0] - timedelta(days=1)], [], []
            ilk = min((x[0] for x in k if x[0] >= donem[0]), default=None)
            acilis = min(x[0] for x in k)
            for g in donem:
                bakiye += hareket[g]
                if g >= acilis:
                    gunluk.append(bakiye)
                if ilk and g >= ilk:
                    ortalamada.append(bakiye)
            yakin(f"kredi {i} min_balance_90d", en_az90, min(gunluk))
            yakin(f"kredi {i} avg_balance_90d", ort90,
                  sum(ortalamada) / len(ortalamada) if ortalamada else bakiye)
            yakin(f"kredi {i} balance_to_payment", oranlar[0], bakiye / taksit)
            yakin(f"kredi {i} min_balance_90d_to_payment", oranlar[1], min(gunluk) / taksit)


KONTROLLER = [("1 Ham veriyi yükle", g1), ("2 stg_accounts", g2), ("3 stg_loans", g3),
            ("4 stg_clients", g4), ("5 stg_transactions", g5), ("6 dim_accounts", g6),
            ("7 loan_features", g7)]


def main():
    if not Path("data/banka.duckdb").exists():
        sys.exit("Veritabanı yok. Önce python -m krediradar.load çalıştır.")
    con = duckdb.connect("data/banka.duckdb", read_only=True)
    tamam = 0
    for ad, f in KONTROLLER:
        try:
            not_ = f(con)
            print(f"[TAMAM]  {ad}" + (f" ({not_})" if not_ else ""))
            tamam += 1
        except duckdb.CatalogException:
            print(f"[YOK]    {ad}: tablo henüz oluşmamış")
        except duckdb.BinderException as e:
            print(f"[HATA]   {ad}: kolon eksik. {str(e).splitlines()[0]}")
        except (Hata, KeyError) as e:
            print(f"[HATA]   {ad}: {e}")
    print(f"\n{tamam}/{len(KONTROLLER)} kontrol tamam")
    sys.exit(tamam != len(KONTROLLER))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
