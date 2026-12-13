"""Modelin ve API'nin ortak dönüşümleri.

Ayrı dosyadadır, çünkü kaydedilen model fonksiyonu modül adıyla arar. train.py
içinde kalsaydı model, train.py dışında açılamazdı.
"""
import numpy as np


def signed_log(x):
    """Para tutarlarındaki uç değerleri yumuşatır, eksi işaretini korur."""
    return np.sign(x) * np.log1p(np.abs(x))


def add_ratios(df):
    """SQL'deki oranların aynısı. Gelir yoksa oran boş kalır, model ortancayı kullanır."""
    payment = df["monthly_payment"]
    return df.assign(
        payment_to_inflow=payment / df["monthly_inflow_90d"].replace(0, np.nan),
        balance_to_payment=df["last_balance_before"] / payment,
        min_balance_90d_to_payment=df["min_balance_90d"] / payment,
    )
