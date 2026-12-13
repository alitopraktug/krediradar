"""data/raw içindeki .asc dosyalarını DuckDB'nin raw şemasına, hepsi metin olarak yükler.

Tekrar çalıştırılabilir: tablolar baştan yazılır, satırlar çoğalmaz.
"""
import sys
from pathlib import Path

import duckdb

TABLOLAR = {"account": "account", "client": "client", "disp": "disp", "order": "orders",
            "trans": "trans", "loan": "loan", "card": "card", "district": "district"}


def main():
    ham = Path("data/raw")
    eksik = [t for t in TABLOLAR if not (ham / f"{t}.asc").exists()]
    if eksik:
        sys.exit(f"Eksik dosya: {eksik}. Önce python -m krediradar.download çalıştır.")
    con = duckdb.connect("data/banka.duckdb")
    con.execute("create schema if not exists raw")
    for dosya, tablo in TABLOLAR.items():
        con.execute(
            f"create or replace table raw.{tablo} as select * from read_csv(?, "
            "delim=';', quote='\"', header=true, all_varchar=true)",
            [str(ham / f"{dosya}.asc")],
        )
        n = con.execute(f"select count(*) from raw.{tablo}").fetchone()[0]
        print(f"raw.{tablo:<9} {n:>9,} satır")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
