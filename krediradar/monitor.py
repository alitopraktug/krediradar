"""Yeni krediler, modelin eğitildiği kredilere hâlâ benziyor mu?

Yeni kredilerin sonucu aylar sonra belli olur. O zamana kadar elimizdeki tek erken
işaret, girdilerin dağılımındaki değişimdir (veri kayması).
"""
import sys

import numpy as np
import pandas as pd

from krediradar.config import FEATURES, REPORTS_DIR
from krediradar.data import read_loans, split_by_time

BINS = 5  # Az kredi var; daha çok aralık PSI'ı rastlantıyla şişirir.


def psi(reference, current, bins=BINS) -> float:
    """Population Stability Index. Aralıklar yalnızca eğitim verisinden öğrenilir."""
    reference, current = pd.Series(reference).dropna(), pd.Series(current).dropna()
    inner = np.unique(np.quantile(reference, np.linspace(0, 1, bins + 1)[1:-1]))
    edges = np.concatenate(([-np.inf], inner, [np.inf]))
    # Her aralığa 0,5 eklemek, boş aralıkta sıfıra bölmeyi önler.
    r = np.histogram(reference, edges)[0] + 0.5
    c = np.histogram(current, edges)[0] + 0.5
    r, c = r / r.sum(), c / c.sum()
    return float(np.sum((c - r) * np.log(c / r)))


def level(value: float) -> str:
    """Yaygın kullanılan sınırlar: 0,10 ve 0,25."""
    return "yüksek" if value >= 0.25 else "orta" if value >= 0.10 else "düşük"


def drift_report(reference: pd.DataFrame, current: pd.DataFrame) -> pd.DataFrame:
    rows = [{"feature": f, "psi": psi(reference[f], current[f])} for f in FEATURES]
    report = pd.DataFrame(rows).sort_values("psi", ascending=False, ignore_index=True)
    report["level"] = report["psi"].map(level)
    return report


def main():
    train, _, new = split_by_time(read_loans())
    report = drift_report(train, new)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report.to_csv(REPORTS_DIR / "drift.csv", index=False)
    print(report.round(3).to_string(index=False))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
