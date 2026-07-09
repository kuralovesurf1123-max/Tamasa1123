from __future__ import annotations

import csv
import io
from typing import Optional

from fastapi import FastAPI, Form, Request, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.database import get_connection, init_db
from app.services.profit_calculator import calculate_profit
from app.services.risk_checker import check_risks
from app.services.yahoo_search import build_search_url, match_score

app = FastAPI(title="Resale Profit Finder", version="0.1.0")
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")


@app.on_event("startup")
def startup() -> None:
    init_db()


def rows_with_profit(sort: str = "recommended") -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT c.*, p.name product_name, p.category, p.jan, p.model_number,
                   p.sale_price_jpy, p.sale_shipping_jpy, p.sales_fee_rate
            FROM yahoo_candidates c
            JOIN products p ON p.id = c.product_id
            """
        ).fetchall()
    enriched = []
    for row in rows:
        profit = calculate_profit(row["sale_price_jpy"], row["current_price_jpy"], row["shipping_jpy"], row["sales_fee_rate"])
        risk_score, risk_warnings = check_risks(row["title"], shipping_jpy=row["shipping_jpy"], seller_rating=row["seller_rating"])
        recommended = profit.estimated_profit_jpy + int(profit.profit_rate * 1000) - risk_score * 100
        item = dict(row)
        item.update({"profit": profit, "risk_score": risk_score, "risk_warnings": risk_warnings, "recommended": recommended})
        enriched.append(item)
    sorters = {
        "profit_rate": lambda x: x["profit"].profit_rate,
        "profit_amount": lambda x: x["profit"].estimated_profit_jpy,
        "ending": lambda x: x["end_time"] or "9999",
        "low_risk": lambda x: -x["risk_score"],
        "recommended": lambda x: x["recommended"],
    }
    reverse = sort != "ending"
    return sorted(enriched, key=sorters.get(sort, sorters["recommended"]), reverse=reverse)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def index(request: Request, sort: str = "recommended") -> HTMLResponse:
    with get_connection() as conn:
        products = conn.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
        keywords = conn.execute("SELECT * FROM watch_keywords ORDER BY id DESC").fetchall()
        bid_candidates = conn.execute(
            """
            SELECT b.*, c.title, c.url, c.current_price_jpy, p.name product_name
            FROM bid_candidates b
            JOIN yahoo_candidates c ON c.id = b.candidate_id
            JOIN products p ON p.id = c.product_id
            ORDER BY b.id DESC
            """
        ).fetchall()
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "products": products, "candidates": rows_with_profit(sort), "keywords": keywords, "bid_candidates": bid_candidates, "sort": sort},
    )


@app.post("/products")
def add_product(name: str = Form(...), category: str = Form(""), jan: str = Form(""), model_number: str = Form(""), source: str = Form("manual"), sale_price_jpy: int = Form(...), sale_shipping_jpy: int = Form(0), sales_fee_rate: float = Form(0.10)):
    with get_connection() as conn:
        conn.execute("INSERT INTO products(name, category, jan, model_number, source, sale_price_jpy, sale_shipping_jpy, sales_fee_rate) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (name, category, jan, model_number, source, sale_price_jpy, sale_shipping_jpy, sales_fee_rate))
    return RedirectResponse("/", status_code=303)


@app.post("/candidates")
def add_candidate(product_id: int = Form(...), title: str = Form(...), current_price_jpy: int = Form(...), buyout_price_jpy: Optional[int] = Form(None), shipping_jpy: Optional[int] = Form(None), end_time: str = Form(""), seller_rating: Optional[float] = Form(None), url: str = Form(...)):
    with get_connection() as conn:
        p = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        score = match_score(p["name"], title, p["jan"], p["model_number"]) if p else 0
        conn.execute("INSERT INTO yahoo_candidates(product_id, title, current_price_jpy, buyout_price_jpy, shipping_jpy, end_time, seller_rating, url, match_score) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (product_id, title, current_price_jpy, buyout_price_jpy, shipping_jpy, end_time, seller_rating, url, score))
    return RedirectResponse("/", status_code=303)


@app.post("/products/import")
async def import_products(file: UploadFile = File(...)):
    content = (await file.read()).decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(content))
    with get_connection() as conn:
        for r in reader:
            conn.execute("INSERT INTO products(name, category, jan, model_number, source, sale_price_jpy, sale_shipping_jpy, sales_fee_rate) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (r.get("name", ""), r.get("category", ""), r.get("jan", ""), r.get("model_number", ""), r.get("source", "csv"), int(r.get("sale_price_jpy", 0)), int(r.get("sale_shipping_jpy", 0)), float(r.get("sales_fee_rate", 0.10))))
    return RedirectResponse("/", status_code=303)


@app.post("/keywords")
def add_keyword(keyword: str = Form(...), category: str = Form(""), max_price_jpy: Optional[int] = Form(None), end_within_hours: Optional[int] = Form(None)):
    with get_connection() as conn:
        conn.execute("INSERT OR IGNORE INTO watch_keywords(keyword, category, max_price_jpy, end_within_hours) VALUES (?, ?, ?, ?)", (keyword, category, max_price_jpy, end_within_hours))
    return RedirectResponse("/", status_code=303)


@app.post("/bid-candidates/{candidate_id}")
def add_bid_candidate(candidate_id: int):
    target = next((c for c in rows_with_profit() if c["id"] == candidate_id), None)
    if target:
        with get_connection() as conn:
            conn.execute("INSERT INTO bid_candidates(candidate_id, max_bid_jpy, note) VALUES (?, ?, ?)", (candidate_id, target["profit"].max_bid_jpy, "最終確認後に商品ページを開く"))
    return RedirectResponse("/", status_code=303)


@app.post("/candidates/{candidate_id}/status")
def update_status(candidate_id: int, status: str = Form(...)):
    with get_connection() as conn:
        conn.execute("UPDATE yahoo_candidates SET status = ? WHERE id = ?", (status, candidate_id))
    return RedirectResponse("/", status_code=303)


@app.get("/yahoo-search-url")
def yahoo_search_url(keyword: str, max_price_jpy: Optional[int] = None):
    return {"url": build_search_url(keyword, max_price_jpy)}
