"""Modelin içinde saklanan dönüşümler.

Ayrı dosyadadır, çünkü kaydedilen model fonksiyonu modül adıyla arar. train.py
içinde kalsaydı model, train.py dışında açılamazdı.
"""
import numpy as np


def signed_log(x):
    """Para tutarlarındaki uç değerleri yumuşatır, eksi işaretini korur."""
    return np.sign(x) * np.log1p(np.abs(x))
