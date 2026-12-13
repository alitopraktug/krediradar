import numpy as np
import pandas as pd
import pytest

from krediradar.data import split_by_time
from krediradar.monitor import drift_report, level, psi
from krediradar.score import report, score
from krediradar.train import candidates, choose, review_metrics
from krediradar.transforms import signed_log


def test_split_has_no_overlap_and_keeps_every_loan():
    dates = pd.to_datetime(["1996-12-31", "1997-01-01", "1997-12-31", "1998-01-01"])
    train, test, new = split_by_time(pd.DataFrame({"loan_date": dates}))
    assert [len(train), len(test), len(new)] == [1, 2, 1]


def test_complex_model_needs_a_clear_gain():
    scores = {"logistic_regression": 0.50, "random_forest": 0.51, "extra_trees": 0.515}
    assert choose(scores) == "logistic_regression"
    assert choose(scores | {"extra_trees": 0.55}) == "extra_trees"


def test_review_metrics():
    y = np.array([True, True, False, False])
    result = review_metrics(y, np.array([0.9, 0.1, 0.8, 0.2]), 0.5)
    assert result == {"flagged": 2, "caught": 1, "precision": 0.5, "recall": 0.5}


def test_signed_log_keeps_sign_and_order():
    assert (np.diff(signed_log(np.array([-100.0, -1.0, 0.0, 1.0, 100.0]))) > 0).all()


def test_saved_model_does_not_depend_on_the_training_script():
    """Fonksiyon __main__ içinde kalırsa kaydedilen model başka programda açılamaz."""
    step = candidates()["logistic_regression"].named_steps["functiontransformer"]
    assert step.func.__module__ == "krediradar.transforms"


def test_model_learns_the_signal(trained):
    _, metadata = trained
    assert metadata["test"]["pr_auc"] > 2 * metadata["test"]["bad_rate"]


def test_scores_are_sorted_probabilities(trained, loans):
    model, metadata = trained
    result = score(loans, model, metadata["threshold"])
    assert result["risk"].between(0, 1).all()
    assert result["risk"].is_monotonic_decreasing
    assert set(result["loan_id"]) == set(loans["loan_id"])


def test_psi_is_zero_for_same_data_and_high_after_shift():
    x = np.random.default_rng(0).normal(size=1000)
    assert psi(x, x) == pytest.approx(0)
    assert level(psi(x, x + 2)) == "yüksek"


def test_drift_report_finds_the_shifted_column(loans):
    changed = loans.assign(amount=loans["amount"] + 80)
    report = drift_report(loans, changed)
    assert report.loc[0, "feature"] == "amount"
    assert (report["level"] == "düşük").sum() == len(report) - 1


def test_report_matches_the_scores(trained, loans):
    model, metadata = trained
    table = report(loans, model, metadata)
    scores = score(loans, model, metadata["threshold"])
    assert table["Kredi no"].tolist() == scores["loan_id"].tolist()
    assert (table["İncelensin mi?"] == "Evet").sum() == scores["needs_review"].sum()
    # En riskli kredilerde asıl neden, uydurma veride riski belirleyen kolon olmalı.
    assert (table["Puanı en çok yükselten"].head(20) == "En düşük bakiye").mean() > 0.8
