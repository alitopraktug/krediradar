"""Kaydedilmiş modelle 1998 kredilerini puanlar ve sonucu dosyaya yazar."""
import json
import sys

import joblib
import pandas as pd

from krediradar.config import FEATURES, METADATA_PATH, MODEL_PATH, REPORTS_DIR
from krediradar.data import read_loans, split_by_time


def load_model():
    return joblib.load(MODEL_PATH), json.loads(METADATA_PATH.read_text(encoding="utf-8"))


def score(df: pd.DataFrame, model, threshold: float) -> pd.DataFrame:
    risk = model.predict_proba(df[FEATURES])[:, 1]
    return pd.DataFrame(
        {"loan_id": df["loan_id"].to_numpy(), "risk": risk, "needs_review": risk >= threshold}
    ).sort_values("risk", ascending=False)


def main():
    model, metadata = load_model()
    _, _, new = split_by_time(read_loans())
    result = score(new, model, metadata["threshold"])
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    result.to_csv(REPORTS_DIR / "scores.csv", index=False)
    print(f"{len(result)} kredi puanlandı, {int(result['needs_review'].sum())} tanesi incelenecek")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
