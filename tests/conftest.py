import numpy as np
import pandas as pd
import pytest

from krediradar.config import FEATURES


@pytest.fixture(scope="session")
def loans():
    """Uydurma krediler: düşük en az bakiye, daha yüksek risk."""
    rng = np.random.default_rng(1)
    n = 400
    df = pd.DataFrame({f: rng.uniform(1, 100, n) for f in FEATURES})
    for f in ("avg_balance_before", "last_balance_before"):
        df[f] += df["min_balance_before"]
    # En düşük ortalamadan, son 90 gün bütün geçmişten tutarsız olmasın.
    df["min_balance_90d"] = df[["min_balance_90d", "last_balance_before"]].min(axis=1).clip(
        lower=df["min_balance_before"])
    df["avg_balance_90d"] += df["min_balance_90d"]
    df["overdraft_interest_90d"] = df["overdraft_interest_count"] // 2
    df["payment_to_inflow"] = df["monthly_payment"] / df["monthly_inflow_90d"]
    df["balance_to_payment"] = df["last_balance_before"] / df["monthly_payment"]
    df["min_balance_90d_to_payment"] = df["min_balance_90d"] / df["monthly_payment"]
    df["is_bad"] = df["min_balance_before"] + rng.normal(0, 10, n) < 20
    df["loan_id"] = np.arange(n)
    df["loan_date"] = pd.date_range("1993-07-01", "1998-12-01", periods=n)
    return df


@pytest.fixture(scope="session")
def trained(loans):
    from krediradar.train import train

    return train(loans)
