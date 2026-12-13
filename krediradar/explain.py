"""Bir puanın nedenini ve eğitimde görülmemiş değerleri gösterir."""
import pandas as pd

from krediradar.config import FEATURES


def effects(df: pd.DataFrame, model, typical: dict[str, float]) -> pd.DataFrame:
    """Her değer tek tek eğitimdeki ortancayla değiştirilince puan ne kadar oynuyor?

    Artı: bu değer puanı yükseltiyor. Birbirine bağlı kolonların etkisi bölünebilir ve
    toplam puanı vermez. Modelin davranışını anlatır, sorunun nedenini kanıtlamaz.
    """
    x = df[FEATURES]
    risk = model.predict_proba(x)[:, 1]
    return pd.DataFrame(
        {f: risk - model.predict_proba(x.assign(**{f: typical[f]}))[:, 1] for f in FEATURES},
        index=df.index,
    )


def unusual(values: dict, ranges: dict[str, list[float]]) -> list[str]:
    """Eğitimdeki en küçük ve en büyük değerin dışında kalan kolonlar."""
    return [f for f, (low, high) in ranges.items()
            if pd.notna(values[f]) and not low <= values[f] <= high]
