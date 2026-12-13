"""Bir puanın nedenini ve eğitimde görülmemiş değerleri gösterir."""
import pandas as pd

from krediradar.config import FEATURES, RATIOS
from krediradar.transforms import add_ratios


def effects(df: pd.DataFrame, model, typical: dict[str, float]) -> pd.DataFrame:
    """Her değer tek tek eğitimdeki ortancayla değiştirilince puan ne kadar oynuyor?

    Artı: bu değer puanı yükseltiyor. Oranlar yeniden hesaplanır: taksit değişince
    "bakiye / taksit" de değişir. Etkilerin toplamı puanı vermez.
    Modelin davranışını anlatır, sorunun nedenini kanıtlamaz.
    """
    x = df[FEATURES]
    raw = [f for f in FEATURES if f not in RATIOS]
    changed = [add_ratios(x.assign(**{f: typical[f]}))[FEATURES] for f in raw]
    # Modeli her kolon için ayrı çağırmak yavaştır; bütün tablolar tek seferde puanlanır.
    risk = model.predict_proba(pd.concat([x, *changed]))[:, 1].reshape(len(raw) + 1, len(x))
    return pd.DataFrame((risk[0] - risk[1:]).T, columns=raw, index=df.index)


def unusual(values: dict, ranges: dict[str, list[float]]) -> list[str]:
    """Eğitimdeki en küçük ve en büyük değerin dışında kalan kolonlar."""
    return [f for f, (low, high) in ranges.items()
            if pd.notna(values[f]) and not low <= values[f] <= high]
