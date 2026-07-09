from __future__ import annotations

RISK_TERMS = ["ジャンク", "動作未確認", "部品取り", "ノークレーム", "返品不可", "難あり", "訳あり"]
FAKE_RISK_TERMS = ["スーパーコピー", "N級", "海外正規", "並行輸入", "真贋不明"]


def check_risks(title: str, description: str = "", shipping_jpy: int | None = None, seller_rating: float | None = None) -> tuple[int, list[str]]:
    text = f"{title} {description}"
    warnings: list[str] = []
    score = 0
    for term in RISK_TERMS:
        if term in text:
            score += 20
            warnings.append(f"注意語句: {term}")
    for term in FAKE_RISK_TERMS:
        if term in text:
            score += 30
            warnings.append(f"ブランド偽物リスク語句: {term}")
    if shipping_jpy is None:
        score += 15
        warnings.append("送料不明")
    if seller_rating is not None and seller_rating < 95:
        score += 15
        warnings.append("出品者評価が低めです")
    return min(score, 100), warnings
