import pandas as pd
import pytest
from fastapi.testclient import TestClient

from krediradar import api

FIELDS = list(api.LoanApplication.model_fields)
INTS = {"duration_months", "account_age_days", "txn_count_before", "overdraft_interest_count",
        "overdraft_interest_90d"}


@pytest.fixture
def client(trained, loans, monkeypatch):
    monkeypatch.setattr(api, "load_model", lambda: trained)
    monkeypatch.setattr(api, "read_loans", loans.copy)
    balances = pd.DataFrame({"loan_id": [7], "month": ["1995-01-01"], "lowest": [-5.0]})
    monkeypatch.setattr(api, "read_monthly_balances", lambda: balances)
    with TestClient(api.app) as c:
        yield c


def body(**changes):
    balances = {"avg_balance_before": 100, "last_balance_before": 100,
                "min_balance_90d": 100, "avg_balance_90d": 100,
                "overdraft_interest_90d": 25}
    return {f: 50 for f in FIELDS} | balances | changes


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_low_balance_is_riskier(client):
    low = client.post("/score", json=body(min_balance_before=2)).json()
    high = client.post("/score", json=body(min_balance_before=95)).json()
    assert low["risk"] > high["risk"]


def test_posted_values_give_the_same_score_as_the_stored_loan(client):
    """API ile SQL aynı özelliği farklı hesaplarsa bu test kırılır."""
    i = 7
    stored = api.app.state.loans
    for f in INTS:
        stored[f] = stored[f].round()
    values = {f: int(stored.loc[i, f]) if f in INTS else stored.loc[i, f] for f in FIELDS}
    posted = client.post("/score", json=values).json()
    assert posted == client.get(f"/loans/{i}/score").json()


def test_zero_income_is_accepted(client):
    assert client.post("/score", json=body(monthly_inflow_90d=0)).status_code == 200


@pytest.mark.parametrize("change", [{"amount": -1}, {"duration_months": 0}, {"unknown": 1},
                                    {"min_balance_before": 500}, {"min_balance_90d": 500},
                                    {"overdraft_interest_90d": 60}])
def test_invalid_input_is_rejected(client, change):
    assert client.post("/score", json=body(**change)).status_code == 422


def test_unknown_loan_is_404(client):
    assert client.get("/loans/999999/score").status_code == 404


def test_page_opens(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "KrediRadar" in response.text


def test_list_is_sorted_and_hides_unfinished_outcomes(client):
    new = client.get("/loans").json()
    assert [r["risk"] for r in new] == sorted((r["risk"] for r in new), reverse=True)
    assert all(r["is_bad"] is None for r in new)
    assert all(r["is_bad"] is not None for r in client.get("/loans?period=test").json())


def test_training_loans_cannot_be_listed(client):
    assert client.get("/loans?period=train").status_code == 422


def test_api_keeps_working_while_the_database_is_locked(client, monkeypatch):
    def locked():
        raise OSError("veritabanı kilitli")

    monkeypatch.setattr(api, "read_loans", locked)
    assert client.get("/loans/7").status_code == 200


def test_low_balance_is_the_main_reason(client):
    result = client.post("/score", json=body(min_balance_before=2)).json()
    top = result["reasons"][0]
    assert top["feature"] == "min_balance_before" and top["effect"] > 0


def test_values_never_seen_in_training_are_marked(client):
    usual = client.post("/score", json=body()).json()["unusual"]
    extreme = client.post("/score", json=body(amount=10_000_000)).json()["unusual"]
    assert set(extreme) - set(usual) == {"amount"}


def test_summary_has_a_label_for_every_feature(client):
    data = client.get("/summary").json()
    assert set(data["labels"]) == set(data["typical"]) == {d["feature"] for d in data["drift"]}
