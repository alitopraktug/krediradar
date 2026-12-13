"""Kaydedilmiş modelle 1998 kredilerini puanlar ve sonucu dosyaya yazar."""
import json
import sys

import joblib
import pandas as pd

from krediradar.config import FEATURES, LABELS, METADATA_PATH, MODEL_PATH, REPORTS_DIR
from krediradar.data import read_loans, split_by_time
from krediradar.explain import effects


def load_model():
    metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
    if metadata["features"] != FEATURES:
        sys.exit("Model eski kolonlarla eğitilmiş. Önce: python -m krediradar.pipeline --train")
    return joblib.load(MODEL_PATH), metadata


def score(df: pd.DataFrame, model, threshold: float) -> pd.DataFrame:
    risk = model.predict_proba(df[FEATURES])[:, 1]
    return pd.DataFrame(
        {"loan_id": df["loan_id"].to_numpy(), "risk": risk, "needs_review": risk >= threshold}
    ).sort_values("risk", ascending=False)


def report(df: pd.DataFrame, model, metadata) -> pd.DataFrame:
    """İncelemeyi yapan kişinin Excel'de açacağı tablo."""
    result = score(df, model, metadata["threshold"]).merge(
        df[["loan_id", "loan_date", "amount", "duration_months"]], on="loan_id"
    )
    change = effects(df, model, metadata["typical"]).set_axis(df["loan_id"]).loc[result["loan_id"]]
    top, size = change.idxmax(axis=1), change.max(axis=1)
    reason = [LABELS[f] if s >= 0.01 else "Belirgin bir neden yok"
              for f, s in zip(top, size, strict=True)]
    return pd.DataFrame({
        "Sıra": range(1, len(result) + 1),
        "Kredi no": result["loan_id"],
        "Kredi tarihi": result["loan_date"].dt.strftime("%d.%m.%Y"),
        "Tutar": result["amount"],
        "Vade (ay)": result["duration_months"].astype(int),
        "Risk puanı (0-100)": (100 * result["risk"]).round(1),
        "İncelensin mi?": result["needs_review"].map({True: "Evet", False: "Hayır"}),
        "Puanı en çok yükselten": reason,
    })


def main():
    model, metadata = load_model()
    _, _, new = split_by_time(read_loans())
    result = report(new, model, metadata)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    # Türkçe Excel doğrudan açabilsin: noktalı virgül, ondalık virgül, BOM.
    result.to_csv(REPORTS_DIR / "scores.csv", index=False, sep=";", decimal=",",
                  encoding="utf-8-sig")
    review = (result["İncelensin mi?"] == "Evet").sum()
    print(f"{len(result)} kredi puanlandı, {review} tanesi incelenecek")
    print(result.head(5).to_string(index=False))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
