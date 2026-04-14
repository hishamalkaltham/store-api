from __future__ import annotations

import csv
import io
import json
import math
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, model_validator

APP_DIR = Path(__file__).resolve().parent
DB_PATH = APP_DIR / "store_system.db"

app = FastAPI(
    title="Store Calculators API",
    version="2.0.0",
    description="نظام محلي كامل لحاسبات المتاجر مع حفظ السجلات وتصدير CSV."
)


# =========================================
# Database
# =========================================
@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_conn() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS calculations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            calculator TEXT NOT NULL,
            input_json TEXT NOT NULL,
            result_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """)


@app.on_event("startup")
def startup_event() -> None:
    init_db()


def save_record(calculator: str, input_data: dict[str, Any], result_data: dict[str, Any]) -> int:
    created_at = datetime.utcnow().isoformat()
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO calculations (calculator, input_json, result_json, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                calculator,
                json.dumps(input_data, ensure_ascii=False),
                json.dumps(result_data, ensure_ascii=False),
                created_at,
            ),
        )
        return int(cur.lastrowid)


def parse_json(text: str) -> dict[str, Any]:
    return json.loads(text)


# =========================================
# Input Models
# =========================================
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


class FullSystemIn(BaseModel):
    cogs: COGSIn
    break_even: BreakEvenIn
    conversion: ConversionIn
    cac: CACIn
    roas: ROASIn
    sell_through: SellThroughIn
    retention: RetentionIn
    bounce: BounceIn
    gmroi: GMROIIn
    budget: BudgetIn


# =========================================
# Utility Calculations
# =========================================
def calc_cogs_value(payload: COGSIn) -> dict[str, Any]:
    total = (
        payload.product_cost
        + payload.manufacturing_cost
        + payload.packaging_cost
        + payload.shipping_cost
    )
    return {
        "cogs": round(total, 2)
    }


def calc_break_even_value(payload: BreakEvenIn) -> dict[str, Any]:
    contribution_margin = payload.selling_price - payload.variable_cost
    break_even_units = math.ceil(payload.fixed_costs / contribution_margin)
    break_even_revenue = break_even_units * payload.selling_price
    return {
        "contribution_margin": round(contribution_margin, 2),
        "break_even_units": break_even_units,
        "break_even_revenue": round(break_even_revenue, 2),
    }


def calc_conversion_value(payload: ConversionIn) -> dict[str, Any]:
    conversion_rate = (payload.buyers / payload.visitors) * 100
    return {
        "conversion_rate_percent": round(conversion_rate, 2)
    }


def calc_cac_value(payload: CACIn) -> dict[str, Any]:
    cac = payload.marketing_cost / payload.new_customers
    return {
        "cac": round(cac, 2)
    }


def calc_roas_value(payload: ROASIn) -> dict[str, Any]:
    roas = payload.ad_revenue / payload.ad_spend
    return {
        "roas": round(roas, 2)
    }


def calc_sell_through_value(payload: SellThroughIn) -> dict[str, Any]:
    sell_through_rate = (payload.units_sold / payload.units_received) * 100
    return {
        "sell_through_rate_percent": round(sell_through_rate, 2)
    }


def calc_retention_value(payload: RetentionIn) -> dict[str, Any]:
    retention_rate = ((payload.customers_end - payload.new_customers) / payload.customers_start) * 100
    return {
        "retention_rate_percent": round(retention_rate, 2)
    }


def calc_bounce_value(payload: BounceIn) -> dict[str, Any]:
    bounce_rate = (payload.bounced_visits / payload.total_visits) * 100
    return {
        "bounce_rate_percent": round(bounce_rate, 2)
    }


def calc_gmroi_value(payload: GMROIIn) -> dict[str, Any]:
    gmroi = payload.gross_margin / payload.average_inventory_cost
    return {
        "gmroi": round(gmroi, 2)
    }


def calc_budget_value(payload: BudgetIn) -> dict[str, Any]:
    net_budget = payload.total_income - payload.total_expenses
    return {
        "net_budget": round(net_budget, 2)
    }


# =========================================
# Routes
# =========================================
@app.get("/")
def root() -> dict[str, Any]:
    return {
        "message": "Store Calculators API is running",
        "docs": "/docs",
        "redoc": "/redoc"
    }


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "ok": True,
        "database": str(DB_PATH),
        "message": "API is running"
    }


@app.post("/calculate/cogs")
def calculate_cogs(payload: COGSIn) -> dict[str, Any]:
    result = calc_cogs_value(payload)
    record_id = save_record("cogs", payload.model_dump(), result)
    return {"id": record_id, "calculator": "cogs", "result": result}


@app.post("/calculate/break-even")
def calculate_break_even(payload: BreakEvenIn) -> dict[str, Any]:
    result = calc_break_even_value(payload)
    record_id = save_record("break_even", payload.model_dump(), result)
    return {"id": record_id, "calculator": "break_even", "result": result}


@app.post("/calculate/conversion-rate")
def calculate_conversion_rate(payload: ConversionIn) -> dict[str, Any]:
    result = calc_conversion_value(payload)
    record_id = save_record("conversion_rate", payload.model_dump(), result)
    return {"id": record_id, "calculator": "conversion_rate", "result": result}


@app.post("/calculate/cac")
def calculate_cac(payload: CACIn) -> dict[str, Any]:
    result = calc_cac_value(payload)
    record_id = save_record("cac", payload.model_dump(), result)
    return {"id": record_id, "calculator": "cac", "result": result}


@app.post("/calculate/roas")
def calculate_roas(payload: ROASIn) -> dict[str, Any]:
    result = calc_roas_value(payload)
    record_id = save_record("roas", payload.model_dump(), result)
    return {"id": record_id, "calculator": "roas", "result": result}


@app.post("/calculate/sell-through")
def calculate_sell_through(payload: SellThroughIn) -> dict[str, Any]:
    result = calc_sell_through_value(payload)
    record_id = save_record("sell_through", payload.model_dump(), result)
    return {"id": record_id, "calculator": "sell_through", "result": result}


@app.post("/calculate/retention")
def calculate_retention(payload: RetentionIn) -> dict[str, Any]:
    result = calc_retention_value(payload)
    record_id = save_record("retention", payload.model_dump(), result)
    return {"id": record_id, "calculator": "retention", "result": result}


@app.post("/calculate/bounce-rate")
def calculate_bounce_rate(payload: BounceIn) -> dict[str, Any]:
    result = calc_bounce_value(payload)
    record_id = save_record("bounce_rate", payload.model_dump(), result)
    return {"id": record_id, "calculator": "bounce_rate", "result": result}


@app.post("/calculate/gmroi")
def calculate_gmroi(payload: GMROIIn) -> dict[str, Any]:
    result = calc_gmroi_value(payload)
    record_id = save_record("gmroi", payload.model_dump(), result)
    return {"id": record_id, "calculator": "gmroi", "result": result}


@app.post("/calculate/budget")
def calculate_budget(payload: BudgetIn) -> dict[str, Any]:
    result = calc_budget_value(payload)
    record_id = save_record("budget", payload.model_dump(), result)
    return {"id": record_id, "calculator": "budget", "result": result}


@app.post("/calculate/full-system")
def calculate_full_system(payload: FullSystemIn) -> dict[str, Any]:
    cogs_result = calc_cogs_value(payload.cogs)
    break_even_result = calc_break_even_value(payload.break_even)
    conversion_result = calc_conversion_value(payload.conversion)
    cac_result = calc_cac_value(payload.cac)
    roas_result = calc_roas_value(payload.roas)
    sell_through_result = calc_sell_through_value(payload.sell_through)
    retention_result = calc_retention_value(payload.retention)
    bounce_result = calc_bounce_value(payload.bounce)
    gmroi_result = calc_gmroi_value(payload.gmroi)
    budget_result = calc_budget_value(payload.budget)

    cogs = cogs_result["cogs"]
    selling_price = payload.break_even.selling_price
    gross_profit_per_unit = selling_price - cogs
    gross_margin_percent = (gross_profit_per_unit / selling_price) * 100 if selling_price > 0 else 0

    result = {
        **cogs_result,
        **break_even_result,
        **conversion_result,
        **cac_result,
        **roas_result,
        **sell_through_result,
        **retention_result,
        **bounce_result,
        **gmroi_result,
        **budget_result,
        "gross_profit_per_unit": round(gross_profit_per_unit, 2),
        "gross_margin_percent": round(gross_margin_percent, 2),
    }

    record_id = save_record("full_system", payload.model_dump(), result)
    return {"id": record_id, "calculator": "full_system", "result": result}


@app.get("/history")
def get_history(limit: int = 50) -> dict[str, Any]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT id, calculator, input_json, result_json, created_at
            FROM calculations
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    items = []
    for row in rows:
        items.append({
            "id": row["id"],
            "calculator": row["calculator"],
            "input": parse_json(row["input_json"]),
            "result": parse_json(row["result_json"]),
            "created_at": row["created_at"],
        })

    return {
        "count": len(items),
        "items": items
    }


@app.get("/history/{record_id}")
def get_history_item(record_id: int) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT id, calculator, input_json, result_json, created_at
            FROM calculations
            WHERE id = ?
            """,
            (record_id,),
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="السجل غير موجود.")

    return {
        "id": row["id"],
        "calculator": row["calculator"],
        "input": parse_json(row["input_json"]),
        "result": parse_json(row["result_json"]),
        "created_at": row["created_at"],
    }


@app.delete("/history/{record_id}")
def delete_history_item(record_id: int) -> dict[str, Any]:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM calculations WHERE id = ?", (record_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="السجل غير موجود.")

    return {
        "ok": True,
        "message": f"تم حذف السجل رقم {record_id}"
    }


@app.delete("/history")
def clear_history() -> dict[str, Any]:
    with get_conn() as conn:
        conn.execute("DELETE FROM calculations")

    return {
        "ok": True,
        "message": "تم حذف جميع السجلات"
    }


@app.get("/export/csv")
def export_history_csv() -> StreamingResponse:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT id, calculator, input_json, result_json, created_at
            FROM calculations
            ORDER BY id DESC
            """
        ).fetchall()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "calculator", "input_json", "result_json", "created_at"])

    for row in rows:
        writer.writerow([
            row["id"],
            row["calculator"],
            row["input_json"],
            row["result_json"],
            row["created_at"],
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="calculations_history.csv"'},
    )