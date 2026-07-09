from __future__ import annotations

from difflib import SequenceMatcher
from urllib.parse import quote_plus


def match_score(product_name: str, candidate_title: str, jan: str = "", model_number: str = "") -> float:
    score = SequenceMatcher(None, product_name.lower(), candidate_title.lower()).ratio() * 70
    if jan and jan in candidate_title:
        score += 20
    if model_number and model_number.lower() in candidate_title.lower():
        score += 10
    return round(min(score, 100), 1)


def build_search_url(keyword: str, max_price_jpy: int | None = None) -> str:
    url = f"https://auctions.yahoo.co.jp/search/search?p={quote_plus(keyword)}"
    if max_price_jpy:
        url += f"&aucmaxprice={max_price_jpy}"
    return url


def search_yahoo_auctions(keyword: str, max_price_jpy: int | None = None) -> list[dict]:
    """Safe placeholder: returns a Yahoo!オークション search URL without scraping or bidding."""
    return [{"title": f"Yahoo!オークションで「{keyword}」を確認", "url": build_search_url(keyword, max_price_jpy)}]
