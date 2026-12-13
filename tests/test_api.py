import pytest
from fastapi.testclient import TestClient

from krediradar import api

FIELDS = list(api.LoanApplication.model_fields)
INTS = {"duration_months", "account_age_days", "txn_count_before", "overdraft_interest_count"}


@pytest.fixture
def client(trained, loans, monkeypatch):
    monkeypatch.setattr(api, "load_model", lambda: trained)
    monkeypatch.setattr(api, "read_loans", lambda: loans)
    with TestClient(api.app) as c:
        yield c


def body(**changes):
    return {f: 50 for f in FIELDS} | changes


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_low_balance_is_riskier(client):
    low = client.post("/score", json=body(min_balance_before=2)).json()
    high = client.post("/score", json=body(min_balance_before=95)).json()
    assert low["risk"] > high["risk"]


def test_posted_values_give_the_same_score_as_the_stored_loan(client, loans):
    """API ile SQL aynı özelliği farklı hesaplarsa bu test kırılır."""
    i = 7
    for f in INTS:
        loans[f] = loans[f].round()
    values = {f: int(loans.loc[i, f]) if f in INTS else loans.loc[i, f] for f in FIELDS}
    posted = client.post("/score", json=values).json()
    assert posted == client.get(f"/loans/{i}/score").json()


def test_zero_income_is_accepted(client):
    assert client.post("/score", json=body(monthly_inflow_90d=0)).status_code == 200


@pytest.mark.parametrize("change", [{"amount": -1}, {"duration_months": 0}, {"unknown": 1}])
def test_invalid_input_is_rejected(client, change):
    assert client.post("/score", json=body(**change)).status_code == 422


def test_unknown_loan_is_404(client):
    assert client.get("/loans/999999/score").status_code == 404
