"""CODShield AI API - routes only, logic lives in scorer/parser/evaluate.

Run:  uvicorn main:app --reload --port 8000
Docs: http://localhost:8000/docs
"""

import os
from functools import lru_cache
from typing import Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from address_parser import parse_address
from batch import score_batch
from evaluate import evaluate, load_orders
from ml_model import LogisticRegression, extract_features
from scorer import score_order

app = FastAPI(
    title="CODShield AI",
    description="Explainable COD RTO risk scorer with partial-prepaid conversion.",
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # demo frontend; restrict in production
    allow_methods=["*"],
    allow_headers=["*"],
)


class OrderIn(BaseModel):
    name: str = Field(..., examples=["Priya Sharma"])
    phone: str = Field(..., examples=["9812345678"])
    address: str = Field(
        ..., examples=["Flat 402, Sai Heights, MG Road, near City Mall, Pune, 411001"]
    )
    pincode: str = Field(..., examples=["411001"])
    city: str = Field(..., examples=["Pune"])
    order_value: float = Field(..., gt=0, examples=[1499])
    past_orders: int = Field(0, ge=0)
    past_rto: int = Field(0, ge=0)
    is_first_order: bool = False
    cancelled_phones: Optional[list[str]] = None
    lang: str = "en"  # en | hi | mr


@app.get("/health")
def health():
    return {"status": "ok", "service": "codshield-ai"}


@lru_cache(maxsize=1)
def _ml_model():
    rows = load_orders()
    return LogisticRegression().fit(
        [extract_features(r) for r in rows], [r["label_rto"] for r in rows]
    )


@app.post("/score")
def score(order: OrderIn):
    data = order.model_dump()
    # Parse first (Gemini if key present, rules fallback otherwise) so the
    # response can show what the system understood from a messy address.
    data["parsed_address"] = parse_address(data["address"])
    lang = data.pop("lang", "en")
    result = score_order(
        data, cancelled_phones=set(data.pop("cancelled_phones") or []), lang=lang
    )
    # ML second opinion: benchmark model probability next to the rule score.
    result["ml_rto_probability"] = round(
        _ml_model().predict_proba_one(extract_features(data)), 3
    )
    return result


class BatchIn(BaseModel):
    orders: list[OrderIn]
    lang: str = "en"


@app.post("/score-batch")
def score_batch_endpoint(payload: BatchIn):
    return score_batch([o.model_dump() for o in payload.orders], lang=payload.lang)


@app.get("/dashboard")
def dashboard(lang: str = "en"):
    """Merchant-morning view over the demo dataset: action split and
    rupees at risk, exactly what dispatch planning needs."""
    return score_batch(load_orders(), lang=lang)


@app.post("/parse-address")
def parse(payload: dict):
    return parse_address(payload.get("address", ""))


@lru_cache(maxsize=1)
def _evaluation():
    return evaluate()


@app.get("/evaluation")
def evaluation():
    return _evaluation()


# Production single-service deploy: if the React build exists next to the
# backend (frontend/dist), serve it at / so one URL is the whole demo.
# Mounted last so API routes above always win.
_DIST = os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")
if os.path.isdir(_DIST):
    app.mount("/", StaticFiles(directory=_DIST, html=True), name="frontend")
