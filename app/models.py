from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class Product:
    id: Optional[int]
    name: str
    category: str = ""
    jan: str = ""
    model_number: str = ""
    source: str = "manual"
    sale_price_jpy: int = 0
    sale_shipping_jpy: int = 0
    sales_fee_rate: float = 0.10


@dataclass
class YahooCandidate:
    id: Optional[int]
    product_id: Optional[int]
    title: str
    current_price_jpy: int
    buyout_price_jpy: Optional[int]
    shipping_jpy: Optional[int]
    end_time: str = ""
    seller_rating: Optional[float] = None
    url: str = ""
    match_score: float = 0.0
    status: str = "watching"
    source: str = "manual"
