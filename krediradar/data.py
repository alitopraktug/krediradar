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


def read_monthly_balances(path=DB_PATH) -> pd.DataFrame:
    """Her kredinin hesabında, kredi gününden önceki ayların en düşük bakiyesi."""
    with duckdb.connect(str(path), read_only=True) as con:
        return con.execute("""
            select l.loan_id, date_trunc('month', t.transaction_date) as month,
                   min(t.balance)::double as lowest
            from main_staging.stg_loans as l
            join main_staging.stg_transactions as t
              on t.account_id = l.account_id and t.transaction_date < l.loan_date
            group by all
            order by l.loan_id, month
        """).df()


def period_of(df: pd.DataFrame) -> pd.Series:
    """Her kredi hangi dönemde: train, test veya new."""
    names = zip(("train", "test", "new"), split_by_time(df), strict=True)
    return pd.concat([pd.Series(name, index=part.index) for name, part in names])


def split_by_time(df: pd.DataFrame):
    """(eğitim, sınav, izleme) döndürür."""
    d = df["loan_date"]
    return df[d < TRAIN_END], df[(d >= TRAIN_END) & (d < TEST_END)], df[d >= TEST_END]
