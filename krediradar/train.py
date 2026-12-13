"""Modeli seçer, 1997 kredilerinde bir kez sınar ve kaydeder.

Seçim yalnızca eğitim verisinde, çapraz doğrulamayla yapılır. Sınav sonucu hiçbir
karara geri beslenmez.
"""
import json
import sys

import joblib
import mlflow
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import (
    RepeatedStratifiedKFold,
    StratifiedKFold,
    cross_val_predict,
    cross_val_score,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from krediradar.config import FEATURES, METADATA_PATH, MLFLOW_URI, MODEL_PATH, REVIEW_SHARE
from krediradar.data import read_loans, split_by_time
from krediradar.transforms import signed_log

# Karmaşık model ancak bu kadar daha iyiyse seçilir; yoksa açıklaması kolay olan kalır.
MIN_GAIN = 0.02


def candidates():
    return {
        "dummy": DummyClassifier(strategy="prior"),
        "logistic_regression": make_pipeline(
            SimpleImputer(strategy="median"),
            FunctionTransformer(signed_log),
            StandardScaler(),
            LogisticRegression(alpha=10, max_iter=2000),
        ),
        "random_forest": make_pipeline(
            SimpleImputer(strategy="median"),
            RandomForestClassifier(n_estimators=300, min_samples_leaf=5, random_state=0),
        ),
        "extra_trees": make_pipeline(
            SimpleImputer(strategy="median"),
            ExtraTreesClassifier(n_estimators=500, min_samples_leaf=3, random_state=0),
        ),
    }


def choose(scores: dict[str, float]) -> str:
    best = max(("random_forest", "extra_trees"), key=scores.get)
    gain = scores[best] - scores["logistic_regression"]
    return best if gain > MIN_GAIN else "logistic_regression"


def review_metrics(y, p, threshold):
    flagged = p >= threshold
    caught = int((flagged & y).sum())
    return {
        "flagged": int(flagged.sum()),
        "caught": caught,
        "precision": caught / max(int(flagged.sum()), 1),
        "recall": caught / max(int(y.sum()), 1),
    }


def bootstrap_interval(metric, y, p, n=2000, seed=0):
    """Küçük sınav kümesindeki belirsizlik: %95 aralık."""
    rng = np.random.default_rng(seed)
    values = []
    while len(values) < n:
        i = rng.integers(0, len(y), len(y))
        if 0 < y[i].sum() < len(y):
            values.append(metric(y[i], p[i]))
    return [float(v) for v in np.percentile(values, [2.5, 97.5])]


def evaluate(y, p, threshold):
    return {
        "loans": len(y),
        "bad": int(y.sum()),
        "bad_rate": float(y.mean()),
        "pr_auc": float(average_precision_score(y, p)),
        "pr_auc_95": bootstrap_interval(average_precision_score, y, p),
        "roc_auc": float(roc_auc_score(y, p)),
        "roc_auc_95": bootstrap_interval(roc_auc_score, y, p),
        "brier": float(brier_score_loss(y, p)),
        **review_metrics(y, p, threshold),
    }


def train(df: pd.DataFrame):
    tr, te, _ = split_by_time(df)
    x, y = tr[FEATURES], tr["is_bad"].to_numpy(bool)

    cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=0)
    cv_scores = {
        name: float(cross_val_score(m, x, y, cv=cv, scoring="average_precision").mean())
        for name, m in candidates().items()
    }
    name = choose(cv_scores)
    model = candidates()[name]

    # Eşik de eğitim verisinden: modelin görmediği parçalardaki tahminlerin en riskli %20'si.
    folds = StratifiedKFold(5, shuffle=True, random_state=0)
    oof = cross_val_predict(model, x, y, cv=folds, method="predict_proba")[:, 1]
    threshold = float(np.quantile(oof, 1 - REVIEW_SHARE))

    model.fit(x, y)
    p = model.predict_proba(te[FEATURES])[:, 1]
    y_test = te["is_bad"].to_numpy(bool)
    importance = permutation_importance(
        model, te[FEATURES], y_test, scoring="average_precision", n_repeats=30, random_state=0
    ).importances_mean
    metadata = {
        "model": name,
        "features": FEATURES,
        "threshold": threshold,
        # Ekranda "tipik değer" olarak gösterilir ve puanın nedenini açıklarken kullanılır.
        "typical": {k: float(v) for k, v in x.median().items()},
        "range": {k: [float(v.min()), float(v.max())] for k, v in x.items()},
        "train_loans": len(tr),
        "train_bad": int(y.sum()),
        "cv_pr_auc": cv_scores,
        "test": evaluate(y_test, p, threshold),
        # Kolon karıştırılınca sınav PR-AUC'si ne kadar düşüyor? Neden-sonuç göstermez.
        "importance": dict(sorted(
            zip(FEATURES, map(float, importance), strict=True), key=lambda kv: -kv[1]
        )),
        # Karşılaştırma: model olmadan yalnızca "taksit / gelir" oranına göre sıralama.
        "test_simple_rule_pr_auc": float(
            average_precision_score(y_test, te["payment_to_inflow"].fillna(np.inf).clip(upper=1e9))
        ),
    }
    return model, metadata


def save(model, metadata):
    MODEL_PATH.parent.mkdir(exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    METADATA_PATH.write_text(json.dumps(metadata, indent=2), encoding="utf-8")


def log_to_mlflow(metadata):
    mlflow.set_tracking_uri(MLFLOW_URI)
    mlflow.set_experiment("krediradar")
    with mlflow.start_run(run_name=metadata["model"]):
        mlflow.log_params({k: metadata[k] for k in ("model", "threshold", "train_loans")})
        mlflow.log_metrics({f"cv_pr_auc_{k}": v for k, v in metadata["cv_pr_auc"].items()})
        mlflow.log_metrics({f"test_{k}": v for k, v in metadata["test"].items()
                            if not isinstance(v, list)})


def main():
    model, metadata = train(read_loans())
    save(model, metadata)
    log_to_mlflow(metadata)
    t = metadata["test"]
    print(f"""Seçilen model: {metadata['model']} (çapraz doğrulama PR-AUC: {
        ', '.join(f'{k} {v:.3f}' for k, v in metadata['cv_pr_auc'].items())})
Sınav (1997): {t['loans']} kredi, {t['bad']} sorunlu
  {t['flagged']} dosya incelemeye ayrıldı, {t['caught']} sorunlu kredi bulundu
  precision %{100 * t['precision']:.0f}, recall %{100 * t['recall']:.0f}
  PR-AUC {t['pr_auc']:.3f} (%95 aralık {t['pr_auc_95'][0]:.2f}-{t['pr_auc_95'][1]:.2f})
Ayrıntılar: {METADATA_PATH}""")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
