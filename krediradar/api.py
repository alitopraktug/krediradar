"""Risk puanı API'si. Çalıştırma: uvicorn krediradar.api:app"""
from contextlib import asynccontextmanager

import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from krediradar.config import FEATURES
from krediradar.data import read_loans
from krediradar.score import load_model, score


class LoanApplication(BaseModel):
    """Kredi gününden önce bilinen değerler. Adlar config.FEATURES ile aynıdır."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    amount: float = Field(gt=0)
    duration_months: int = Field(gt=0, le=120)
    monthly_payment: float = Field(gt=0)
    account_age_days: int = Field(ge=0)
    txn_count_before: int = Field(ge=0)
    avg_balance_before: float
    min_balance_before: float
    last_balance_before: float
    overdraft_interest_count: int = Field(ge=0)
    monthly_inflow_90d: float = Field(ge=0)
    monthly_outflow_90d: float = Field(ge=0)


class RiskResult(BaseModel):
    risk: float
    needs_review: bool
    model: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.model, app.state.metadata = load_model()
    yield


app = FastAPI(title="KrediRadar", lifespan=lifespan)


def to_result(df: pd.DataFrame) -> RiskResult:
    meta = app.state.metadata
    row = score(df, app.state.model, meta["threshold"]).iloc[0]
    return RiskResult(risk=row["risk"], needs_review=row["needs_review"], model=meta["model"])


@app.get("/health")
def health():
    return {"status": "ok", "model": app.state.metadata["model"]}


@app.post("/score")
def score_application(application: LoanApplication) -> RiskResult:
    values = application.model_dump()
    # SQL'deki tanımın aynısı: gelir yoksa oran boş kalır, model ortancayı kullanır.
    inflow = values["monthly_inflow_90d"]
    values["payment_to_inflow"] = values["monthly_payment"] / inflow if inflow else None
    df = pd.DataFrame([values | {"loan_id": 0}])
    df[FEATURES] = df[FEATURES].astype(float)
    return to_result(df)


@app.get("/loans/{loan_id}/score")
def score_existing(loan_id: int) -> RiskResult:
    df = read_loans()
    df = df[df["loan_id"] == loan_id]
    if df.empty:
        raise HTTPException(404, "Kredi bulunamadı")
    return to_result(df)
