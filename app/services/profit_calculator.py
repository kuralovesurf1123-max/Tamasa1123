from __future__ import annotations

from dataclasses import dataclass
import os


@dataclass
class ProfitResult:
    total_cost_jpy: int
    estimated_profit_jpy: int
    profit_rate: float
    max_bid_jpy: int
    is_profitable: bool
    warnings: list[str]


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except ValueError:
        return default


def calculate_profit(
    sale_price_jpy: int,
    purchase_price_jpy: int,
    purchase_shipping_jpy: int | None,
    sales_fee_rate: float = 0.10,
    packing_cost_jpy: int | None = None,
    outbound_shipping_jpy: int | None = None,
    return_risk_rate: float | None = None,
    other_cost_jpy: int = 0,
) -> ProfitResult:
    warnings: list[str] = []
    min_rate = _env_float("MIN_PROFIT_RATE", 0.20)
    min_profit = int(_env_float("MIN_PROFIT_AMOUNT_JPY", 3000))
    packing = packing_cost_jpy if packing_cost_jpy is not None else int(_env_float("DEFAULT_PACKING_COST_JPY", 300))
    outbound = outbound_shipping_jpy if outbound_shipping_jpy is not None else int(_env_float("DEFAULT_DOMESTIC_SHIPPING_JPY", 1000))
    risk_rate = return_risk_rate if return_risk_rate is not None else _env_float("DEFAULT_RETURN_RISK_RATE", 0.03)

    if purchase_shipping_jpy is None:
        purchase_shipping_jpy = 0
        warnings.append("送料不明のため仕入送料0円で仮計算しています")

    sales_fee = round(sale_price_jpy * sales_fee_rate)
    return_risk_cost = round(sale_price_jpy * risk_rate)
    total_cost = purchase_price_jpy + purchase_shipping_jpy + sales_fee + packing + outbound + return_risk_cost + other_cost_jpy
    profit = sale_price_jpy - total_cost
    base_purchase = max(purchase_price_jpy + purchase_shipping_jpy, 1)
    profit_rate = profit / base_purchase
    max_bid = max(0, sale_price_jpy - purchase_shipping_jpy - sales_fee - packing - outbound - return_risk_cost - other_cost_jpy - min_profit)

    if profit < 0:
        warnings.append("赤字リスクがあります")
    if profit_rate < min_rate:
        warnings.append(f"利益率が最低条件（{min_rate:.0%}）未満です")
    if profit < min_profit:
        warnings.append(f"利益額が最低条件（{min_profit:,}円）未満です")

    return ProfitResult(total_cost, profit, profit_rate, max_bid, profit_rate >= min_rate and profit >= min_profit, warnings)
