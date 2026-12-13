"""Berka veri setini (yaklaşık 18 MB) İnternet Arşivi'ndeki kopyadan indirir."""
import hashlib
import sys
import urllib.request
import zipfile
from pathlib import Path

URL = ("https://web.archive.org/web/20210508083251id_/"
       "https://sorry.vse.cz/~berka/challenge/pkdd1999/data_berka.zip")
# Dosya bozulur veya değişirse sonuçlar sessizce değişmesin.
SHA256 = "affa4477572e9d8f2de6beff8a525d37c056d5d8e4a9670dd8c7636208c002ce"
HEDEF = Path("data/raw")
ZIP = Path("data/data_berka.zip")
TABLOLAR = ["account", "client", "disp", "order", "trans", "loan", "card", "district"]


def main():
    HEDEF.mkdir(parents=True, exist_ok=True)
    if not ZIP.exists():
        print("İndiriliyor, birkaç dakika sürebilir...")
        gecici = ZIP.with_suffix(".part")
        urllib.request.urlretrieve(URL, gecici)
        gecici.replace(ZIP)
    if hashlib.sha256(ZIP.read_bytes()).hexdigest() != SHA256:
        sys.exit(f"{ZIP} beklenen dosya değil. Silip yeniden indir.")
    with zipfile.ZipFile(ZIP) as z:
        # Yalnızca beklenen dosyaları, bizim verdiğimiz adla çıkarır.
        bulunan = {Path(n).name.lower(): n for n in z.namelist()}
        eksik = [t for t in TABLOLAR if f"{t}.asc" not in bulunan]
        if eksik:
            sys.exit(f"Zip içinde eksik dosya var: {eksik}. Bulunanlar: {list(bulunan)}")
        for t in TABLOLAR:
            (HEDEF / f"{t}.asc").write_bytes(z.read(bulunan[f"{t}.asc"]))
    (HEDEF / "ORNEK").unlink(missing_ok=True)
    print("Hazır:", HEDEF)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
