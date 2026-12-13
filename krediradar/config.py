"""Bütün modüllerin ortak ayarları. Yollar proje kök klasörüne göredir."""
from pathlib import Path

DB_PATH = Path("data/banka.duckdb")
MODEL_PATH = Path("artifacts/model.joblib")
METADATA_PATH = Path("artifacts/metadata.json")
REPORTS_DIR = Path("data/reports")
MLFLOW_URI = "sqlite:///data/mlflow.db"

# Zaman ayrımı sonuçlara bakılmadan seçildi.
TRAIN_END = "1997-01-01"  # bundan önceki krediler: eğitim
TEST_END = "1998-01-01"   # 1997: tek seferlik sınav; 1998 ve sonrası: yalnızca izleme

# Cinsiyet, yaş ve bölge bilerek kullanılmaz: kredi kararında ayrımcılığa yol açabilir.
FEATURES = [
    "amount",
    "duration_months",
    "monthly_payment",
    "account_age_days",
    "txn_count_before",
    "avg_balance_before",
    "min_balance_before",
    "last_balance_before",
    "overdraft_interest_count",
    "monthly_inflow_90d",
    "monthly_outflow_90d",
    "payment_to_inflow",
]

# Varsayım: banka, kredilerin en riskli %20'sini elle inceleyebiliyor.
REVIEW_SHARE = 0.20
