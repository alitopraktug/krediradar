"""Bütün adımları sırayla çalıştırır; bir adım hata verirse durur.

python -m krediradar.pipeline           -> yükle, dönüştür, kontrol et, puanla, izle
python -m krediradar.pipeline --train   -> aynısı, puanlamadan önce modeli yeniden eğitir
"""
import argparse
import subprocess
import sys
import time


def steps(with_training: bool, python: str = sys.executable):
    """(adım adı, komut) çiftleri. Airflow akışı da aynı listeyi kullanır.

    Her adım ayrı süreçtir: DuckDB dosyasına aynı anda tek süreç yazabilir.
    """

    def module(name):
        return [python, "-m", f"krediradar.{name}"]

    yield "load", module("load")
    dbt = "from dbt.cli.main import cli; cli()"
    yield "transform", [python, "-c", dbt, "build", "--profiles-dir", "."]
    yield "check", module("check")
    if with_training:
        yield "train", module("train")
    yield "score", module("score")
    yield "monitor", module("monitor")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", action="store_true")
    for name, command in steps(parser.parse_args().train):
        print(f"\n=== {name}", flush=True)
        start = time.perf_counter()
        code = subprocess.run(command).returncode
        if code:
            sys.exit(f"{name} adımı hata verdi, akış durdu")
        print(f"=== {name} bitti ({time.perf_counter() - start:.1f} sn)", flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
