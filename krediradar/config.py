"""Bütün modüllerin ortak ayarları. Yollar proje kök klasörüne göredir."""
from pathlib import Path

DB_PATH = Path("data/banka.duckdb")
MODEL_PATH = Path("artifacts/model.joblib")
METADATA_PATH = Path("artifacts/metadata.json")
REPORTS_DIR = Path("data/reports")
SAMPLE_MARK = Path("data/raw/ORNEK")  # veri uydurmaysa bu dosya vardır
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
    "overdraft_interest_90d",
    "min_balance_90d",
    "avg_balance_90d",
    "monthly_inflow_90d",
    "monthly_outflow_90d",
    "payment_to_inflow",
    "balance_to_payment",
    "min_balance_90d_to_payment",
]
# Bunlar ötekilerden hesaplanır (transforms.add_ratios); kullanıcıdan istenmez.
RATIOS = ["payment_to_inflow", "balance_to_payment", "min_balance_90d_to_payment"]

# Ekranda ve puan dosyasında görünen adlar.
LABELS = {
    "amount": "Kredi tutarı",
    "duration_months": "Vade (ay)",
    "monthly_payment": "Aylık taksit",
    "account_age_days": "Hesap yaşı (gün)",
    "txn_count_before": "Krediden önceki işlem sayısı",
    "avg_balance_before": "Ortalama bakiye",
    "min_balance_before": "En düşük bakiye",
    "last_balance_before": "Son bakiye",
    "overdraft_interest_count": "Eksi bakiye faizi sayısı",
    "overdraft_interest_90d": "Son 90 günde eksi bakiye faizi",
    "min_balance_90d": "Son 90 günün en düşük bakiyesi",
    "avg_balance_90d": "Son 90 günün ortalama bakiyesi",
    "monthly_inflow_90d": "Son 90 günde aylık giriş",
    "monthly_outflow_90d": "Son 90 günde aylık çıkış",
    "payment_to_inflow": "Taksit / aylık giriş",
    "balance_to_payment": "Son bakiye / taksit",
    "min_balance_90d_to_payment": "90 günün en düşük bakiyesi / taksit",
}

# Varsayım: banka, kredilerin en riskli %20'sini elle inceleyebiliyor.
REVIEW_SHARE = 0.20
