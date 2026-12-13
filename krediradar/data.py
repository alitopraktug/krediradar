"""dbt'nin ürettiği kredi özelliklerini okur ve zamana göre ayırır."""
import duckdb
import pandas as pd

from krediradar.config import DB_PATH, FEATURES, TEST_END, TRAIN_END


def read_loans(path=DB_PATH) -> pd.DataFrame:
    with duckdb.connect(str(path), read_only=True) as con:
        df = con.execute("select * from main_marts.loan_features order by loan_date, loan_id").df()
    df[FEATURES] = df[FEATURES].astype(float)
    df["loan_date"] = pd.to_datetime(df["loan_date"])
    return df


def split_by_time(df: pd.DataFrame):
    """(eğitim, sınav, izleme) döndürür."""
    d = df["loan_date"]
    return df[d < TRAIN_END], df[(d >= TRAIN_END) & (d < TEST_END)], df[d >= TEST_END]
