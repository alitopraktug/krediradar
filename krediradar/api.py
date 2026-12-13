"""Risk puanı API'si ve inceleme ekranı. Çalıştırma: uvicorn krediradar.api:app"""
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal, Self

import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator

from krediradar.config import FEATURES, LABELS, SAMPLE_MARK
from krediradar.data import period_of, read_loans, read_monthly_balances
from krediradar.explain import effects, unusual
from krediradar.monitor import drift_report
from krediradar.score import load_model, score
from krediradar.transforms import add_ratios

PAGE = Path(__file__).parent / "static" / "index.html"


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
    overdraft_interest_90d: int = Field(ge=0)
    min_balance_90d: float
    avg_balance_90d: float
    monthly_inflow_90d: float = Field(ge=0)
    monthly_outflow_90d: float = Field(ge=0)

    @model_validator(mode="after")
    def values_agree(self) -> Self:
        # Son bakiye hareketlerin toplamıdır; kuruş yuvarlaması için 5 birim pay bırakılır.
        if self.min_balance_before > min(
            self.avg_balance_before, self.last_balance_before, self.min_balance_90d
        ) + 5:
            raise ValueError("En düşük bakiye, öteki bakiyelerden büyük olamaz")
        if self.min_balance_90d > min(self.avg_balance_90d, self.last_balance_before) + 5:
            raise ValueError(
                "Son 90 günün en düşük bakiyesi, aynı dönemin ortalamasından "
                "veya son bakiyeden büyük olamaz")
        if self.overdraft_interest_90d > self.overdraft_interest_count:
            raise ValueError("Son 90 gündeki faiz sayısı, toplam faiz sayısından büyük olamaz")
        return self


class Reason(BaseModel):
    feature: str
    value: float | None
    typical: float
    effect: float  # bu değer tipik olsaydı puan bu kadar düşük (artıysa) olurdu


class RiskResult(BaseModel):
    risk: float
    needs_review: bool
    model: str
    reasons: list[Reason]
    unusual: list[str]  # eğitim verisindeki aralığın dışında kalan değerler


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Her şey açılışta bir kez okunur: günlük akış veritabanına yazarken API çalışmaya devam eder.
    # Yeni veriyi görmek için API yeniden başlatılır.
    try:
        model, meta = load_model()
        loans, balances = read_loans(), read_monthly_balances()
    except FileNotFoundError as e:
        raise RuntimeError("Model yok. Önce: python -m krediradar.pipeline --train") from e
    loans["period"] = period_of(loans)
    scores = score(loans, model, meta["threshold"])
    app.state.model, app.state.metadata = model, meta
    app.state.loans = loans.merge(scores, on="loan_id")
    app.state.balances = balances
    app.state.drift = drift_report(loans[loans.period == "train"], loans[loans.period == "new"])
    yield


app = FastAPI(title="KrediRadar", lifespan=lifespan)


def clean(value):
    return None if pd.isna(value) else float(value)


def to_result(df: pd.DataFrame) -> RiskResult:
    meta, model = app.state.metadata, app.state.model
    row = score(df, model, meta["threshold"]).iloc[0]
    values = df.iloc[0]
    effect = effects(df, model, meta["typical"]).iloc[0]
    return RiskResult(
        risk=row["risk"],
        needs_review=row["needs_review"],
        model=meta["model"],
        reasons=[
            Reason(feature=f, value=clean(values[f]), typical=meta["typical"][f], effect=effect[f])
            for f in effect.abs().sort_values(ascending=False).index
        ],
        unusual=unusual(values, meta["range"]),
    )


def find_loan(loan_id: int) -> pd.DataFrame:
    df = app.state.loans
    df = df[df["loan_id"] == loan_id]
    if df.empty:
        raise HTTPException(404, "Kredi bulunamadı")
    return df


@app.get("/", include_in_schema=False)
def page():
    return FileResponse(PAGE)


@app.get("/health")
def health():
    return {"status": "ok", "model": app.state.metadata["model"]}


@app.get("/summary")
def summary():
    """Ekranın üst bilgileri: sınav sonucu, eşik, tipik değerler ve veri kayması."""
    meta = app.state.metadata
    return {
        "labels": LABELS,
        "is_sample": SAMPLE_MARK.exists(),
        "drift": app.state.drift.to_dict("records"),
        **{k: meta[k] for k in ("model", "threshold", "typical", "test", "importance",
                                "train_loans", "test_simple_rule_pr_auc")},
    }


@app.get("/loans")
def list_loans(period: Literal["new", "test"] = "new"):
    """Riske göre sıralı krediler. Eğitim kredileri yok: model onların sonucunu gördü."""
    df = app.state.loans
    df = df[df["period"] == period].sort_values("risk", ascending=False)
    return [
        {
            "loan_id": int(r.loan_id), "loan_date": str(r.loan_date.date()),
            "amount": float(r.amount), "duration_months": int(r.duration_months),
            "risk": float(r.risk), "needs_review": bool(r.needs_review),
            # 1998 kredilerinin çoğu sürüyor; sonuçları kesinmiş gibi gösterilmez.
            "is_bad": bool(r.is_bad) if period == "test" else None,
        }
        for r in df.itertuples()
    ]


@app.get("/loans/{loan_id}")
def loan_detail(loan_id: int):
    df = find_loan(loan_id)
    r = df.iloc[0]
    b = app.state.balances
    b = b[b["loan_id"] == loan_id]
    return {
        "loan_id": loan_id, "loan_date": str(r.loan_date.date()), "period": r.period,
        "is_bad": bool(r.is_bad) if r.period != "new" else None,
        "values": {f: clean(r[f]) for f in FEATURES},
        "balances": [{"month": str(m)[:7], "lowest": float(v)}
                     for m, v in zip(b["month"], b["lowest"], strict=True)],
        "result": to_result(df),
    }


@app.get("/loans/{loan_id}/score")
def score_existing(loan_id: int) -> RiskResult:
    return to_result(find_loan(loan_id))


@app.post("/score")
def score_application(application: LoanApplication) -> RiskResult:
    df = add_ratios(pd.DataFrame([application.model_dump()]).astype(float)).assign(loan_id=0)
    return to_result(df)
