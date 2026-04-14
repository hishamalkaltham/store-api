from __future__ import annotations

import csv
import io
import json
import math
import os
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import create_engine, String, Text, Integer, DateTime, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not set")

app = FastAPI(
    title="Store Calculators API",
    version="3.0.0",
    description="Cloud-ready Store Calculators API"
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)


class Base(DeclarativeBase):
    pass


class Calculation(Base):
    __tablename__ = "calculations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    calculator: Mapped[str] = mapped_column(String(100), nullable=False)
    input_json: Mapped[str] = mapped_column(Text, nullable=False)
    result_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(engine)


def save_record(calculator: str, input_data: dict[str, Any], result_data: dict[str, Any]) -> int:
    with Session(engine) as session:
        row = Calculation(
            calculator=calculator,
            input_json=json.dumps(input_data, ensure_ascii=False),
            result_json=json.dumps(result_data, ensure_ascii=False),
            created_at=datetime.now(timezone.utc),
        )
        session.add(row)
        session.commit()
        session.refresh(row)
        return row.id


class COGSIn(BaseModel):
    product_cost: float = Field(ge=0)
    manufacturing_cost: float = Field(ge=0, default=0)
    packaging_cost: float = Field(ge=0, default=0)
    shipping_cost: float = Field(ge=0, default=0)


class BreakEvenIn(BaseModel):
    fixed_costs: float = Field(ge=0)
    selling_price: float = Field(gt=0)
    variable_cost: float = Field(ge=0)

    @model_validator(mode="after")
    def validate_margin(self):
        if self.selling_price <= self.variable_cost:
            raise ValueError("سعر البيع يجب أن يكون أكبر من التكلفة المتغيرة.")
        return self


class ConversionIn(BaseModel):
    visitors: float = Field(gt=0)
    buyers: float = Field(ge=0)


class CACIn(BaseModel):
    marketing_cost: float = Field(ge=0)
    new_customers: float = Field(gt=0)


class ROASIn(BaseModel):
    ad_revenue: float = Field(ge=0)
    ad_spend: float = Field(gt=0)


class SellThroughIn(BaseModel):
    units_sold: float = Field(ge=0)
    units_received: float = Field(gt=0)


class RetentionIn(BaseModel):
    customers_start: float = Field(gt=0)
    customers_end: float = Field(ge=0)
    new_customers: float = Field(ge=0)


class BounceIn(BaseModel):
    bounced_visits: float = Field(ge=0)
    total_visits: float = Field(gt=0)


class GMROIIn(BaseModel):
    gross_margin: float = Field(ge=0)
    average_inventory_cost: float = Field(gt=0)


class BudgetIn(BaseModel):
    total_income: float
    total_expenses: float


@app.get("/")
def root():
    return {"message": "Store Calculators API is running", "docs": "/docs"}


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/calculate/cogs")
def calculate_cogs(payload: COGSIn):
    total = (
        payload.product_cost
        + payload.manufacturing_cost
        + payload.packaging_cost
        + payload.shipping_cost
    )
    result = {"cogs": round(total, 2)}
    record_id = save_record("cogs", payload.model_dump(), result)
    return {"id": record_id, "calculator": "cogs", "result": result}


@app.post("/calculate/break-even")
def calculate_break_even(payload: BreakEvenIn):
    contribution_margin = payload.selling_price - payload.variable_cost
    units = math.ceil(payload.fixed_costs / contribution_margin)
    revenue = units * payload.selling_price
    result = {
        "contribution_margin": round(contribution_margin, 2),
        "break_even_units": units,
        "break_even_revenue": round(revenue, 2),
    }
    record_id = save_record("break_even", payload.model_dump(), result)
    return {"id": record_id, "calculator": "break_even", "result": result}


@app.post("/calculate/conversion-rate")
def calculate_conversion(payload: ConversionIn):
    rate = (payload.buyers / payload.visitors) * 100
    result = {"conversion_rate_percent": round(rate, 2)}
    record_id = save_record("conversion_rate", payload.model_dump(), result)
    return {"id": record_id, "calculator": "conversion_rate", "result": result}


@app.post("/calculate/cac")
def calculate_cac(payload: CACIn):
    value = payload.marketing_cost / payload.new_customers
    result = {"cac": round(value, 2)}
    record_id = save_record("cac", payload.model_dump(), result)
    return {"id": record_id, "calculator": "cac", "result": result}


@app.post("/calculate/roas")
def calculate_roas(payload: ROASIn):
    value = payload.ad_revenue / payload.ad_spend
    result = {"roas": round(value, 2)}
    record_id = save_record("roas", payload.model_dump(), result)
    return {"id": record_id, "calculator": "roas", "result": result}


@app.post("/calculate/sell-through")
def calculate_sell_through(payload: SellThroughIn):
    value = (payload.units_sold / payload.units_received) * 100
    result = {"sell_through_rate_percent": round(value, 2)}
    record_id = save_record("sell_through", payload.model_dump(), result)
    return {"id": record_id, "calculator": "sell_through", "result": result}


@app.post("/calculate/retention")
def calculate_retention(payload: RetentionIn):
    value = ((payload.customers_end - payload.new_customers) / payload.customers_start) * 100
    result = {"retention_rate_percent": round(value, 2)}
    record_id = save_record("retention", payload.model_dump(), result)
    return {"id": record_id, "calculator": "retention", "result": result}


@app.post("/calculate/bounce-rate")
def calculate_bounce(payload: BounceIn):
    value = (payload.bounced_visits / payload.total_visits) * 100
    result = {"bounce_rate_percent": round(value, 2)}
    record_id = save_record("bounce_rate", payload.model_dump(), result)
    return {"id": record_id, "calculator": "bounce_rate", "result": result}


@app.post("/calculate/gmroi")
def calculate_gmroi(payload: GMROIIn):
    value = payload.gross_margin / payload.average_inventory_cost
    result = {"gmroi": round(value, 2)}
    record_id = save_record("gmroi", payload.model_dump(), result)
    return {"id": record_id, "calculator": "gmroi", "result": result}


@app.post("/calculate/budget")
def calculate_budget(payload: BudgetIn):
    value = payload.total_income - payload.total_expenses
    result = {"net_budget": round(value, 2)}
    record_id = save_record("budget", payload.model_dump(), result)
    return {"id": record_id, "calculator": "budget", "result": result}


@app.get("/history")
def get_history(limit: int = 50):
    with Session(engine) as session:
        rows = session.scalars(
            select(Calculation).order_by(Calculation.id.desc()).limit(limit)
        ).all()

    items = []
    for row in rows:
        items.append({
            "id": row.id,
            "calculator": row.calculator,
            "input": json.loads(row.input_json),
            "result": json.loads(row.result_json),
            "created_at": row.created_at.isoformat(),
        })

    return {"count": len(items), "items": items}


@app.get("/export/csv")
def export_csv():
    with Session(engine) as session:
        rows = session.scalars(
            select(Calculation).order_by(Calculation.id.desc())
        ).all()

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["id", "calculator", "input_json", "result_json", "created_at"])
    for row in rows:
        writer.writerow([row.id, row.calculator, row.input_json, row.result_json, row.created_at.isoformat()])

    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="calculations_history.csv"'},
    )