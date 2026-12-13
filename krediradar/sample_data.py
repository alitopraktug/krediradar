"""Otomatik testlerde akışı denemek için küçük, uydurma bir veri seti üretir.

Bu veriyle çıkan model sonuçlarının hiçbir anlamı yoktur.
"""
import random
import sys
from datetime import date, timedelta
from pathlib import Path


def yaz(ad, basliklar, satirlar):
    with open(f"data/raw/{ad}.asc", "w", encoding="ascii", newline="") as f:
        for s in [basliklar, *satirlar]:
            f.write(";".join(f'"{x}"' if isinstance(x, str) else str(x) for x in s) + "\r\n")


def main():
    if Path("data/raw/trans.asc").exists() and not Path("data/raw/ORNEK").exists():
        sys.exit("data/raw içinde gerçek veri var, üzerine yazılmadı.")
    Path("data/raw").mkdir(parents=True, exist_ok=True)
    Path("data/raw/ORNEK").touch()
    r = random.Random(7)

    def k(d):
        return d.strftime("%y%m%d")

    hesap, musteri, disp, kredi, islem = [], [], [], [], []
    tid = 0
    for a in range(1, 601):
        acilis = date(1993, 1, 1) + timedelta(r.randrange(1900))
        hesap.append((a, r.randint(1, 5),
                      r.choice(["POPLATEK MESICNE", "POPLATEK TYDNE", "POPLATEK PO OBRATU"]),
                      k(acilis)))
        for tip in ["OWNER"] + (["DISPONENT"] if a % 4 == 0 else []):
            c = len(musteri) + 1
            dogum = date(1911, 1, 1) + timedelta(r.randrange(25000))
            ay = dogum.month + (50 if c % 2 else 0)
            musteri.append((c, f"{dogum:%y}{ay:02}{dogum:%d}", r.randint(1, 5)))
            disp.append((c, c, a, tip))
        kredi_gunu = acilis + timedelta(200)
        if a % 2 == 0:
            kredi.append((a + 500, a, k(kredi_gunu), 12000, 12, 1000.0, "ABCD"[a // 2 % 4]))
        bakiye = 0.0
        for n in range(60):
            tid += 1
            gun_ = kredi_gunu if n == 40 else acilis + timedelta(n * 5)
            tip = r.choice(["PRIJEM", "VYDAJ", "VYBER"])
            tutar = float(r.randint(100, 900))
            if n == 0:  # gerçek veride de her hesap para yatırarak başlar
                tip, tutar = "PRIJEM", 5000.0
            bakiye += tutar if tip == "PRIJEM" else -tutar
            islem.append((tid, a, k(gun_), tip, "VKLAD", tutar, bakiye,
                          r.choice(["", " ", "SIPO", "UROK"]), "", ""))
    r.shuffle(islem)
    yaz("account", ("account_id", "district_id", "frequency", "date"), hesap)
    yaz("client", ("client_id", "birth_number", "district_id"), musteri)
    yaz("disp", ("disp_id", "client_id", "account_id", "type"), disp)
    yaz("order", ("order_id", "account_id", "bank_to", "account_to", "amount", "k_symbol"),
        [(1, 1, "YZ", "87144583", 2452.0, "SIPO")])
    yaz("trans", ("trans_id", "account_id", "date", "type", "operation", "amount", "balance",
                  "k_symbol", "bank", "account"), islem)
    yaz("loan", ("loan_id", "account_id", "date", "amount", "duration", "payments", "status"),
        kredi)
    yaz("card", ("card_id", "disp_id", "type", "issued"), [(1, 1, "classic", "931107 00:00:00")])
    yaz("district", tuple(f"A{i}" for i in range(1, 17)),
        [(i, "Sehir", "Bolge", *[1] * 13) for i in range(1, 6)])
    print("Uydurma örnek veri hazır: data/raw")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
