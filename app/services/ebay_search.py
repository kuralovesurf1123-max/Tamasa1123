from __future__ import annotations

import os
import requests


def browse_ebay(keyword: str, limit: int = 10) -> list[dict]:
    token = os.getenv("EBAY_ACCESS_TOKEN")
    if not token:
        return []
    marketplace = os.getenv("EBAY_MARKETPLACE_ID", "EBAY_US")
    resp = requests.get(
        "https://api.ebay.com/buy/browse/v1/item_summary/search",
        params={"q": keyword, "limit": limit},
        headers={"Authorization": f"Bearer {token}", "X-EBAY-C-MARKETPLACE-ID": marketplace},
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json().get("itemSummaries", [])
