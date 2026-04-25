"""
Trust Score 引擎 — 規則式打分（可解釋）。

設計原則：
- 給每個扣分/加分都附「人類看得懂的理由」(中英)
- 最終回傳 0~100 的 score、level、breakdown list
- 評審看到 breakdown 就知道 AI 為什麼這樣打分
"""
from typing import Dict, Any, List


BASELINE_SCORE = 50

# 高風險關鍵字（旅宿描述、URL、標題）
HIGH_RISK_KEYWORDS = [
    "日租", "短租", "包月", "整層", "頂加", "頂樓加蓋",
    "違章", "套房短租", "no_license", "套房日租",
    "免登記", "私人公寓", "民宅",
]

# 加分關鍵字（合法旅館常見字）
LEGAL_KEYWORDS = [
    "旅館業", "民宿", "合法", "登記證",
    "Hotel", "Hostel", "B&B (registered)",
]


def calculate_trust_score(features: Dict[str, Any]) -> Dict[str, Any]:
    """
    features 預期欄位：
      - is_in_legal_registry: bool
      - matched_legal_name: str | None
      - description_text: str (listing 標題 + 描述)
      - host_listing_count: int (該房東總共有多少 listings)
      - photo_reused_count: int (照片在他處重複被找到的次數)
      - review_anomaly_score: float (0~1, 越高越異常)
      - nearby_alternatives_count: int
    """
    score = BASELINE_SCORE
    breakdown: List[Dict[str, Any]] = []

    # ---- Rule 1: 合法登記 ----
    if features.get("is_in_legal_registry"):
        delta = +35
        score += delta
        breakdown.append({
            "rule": "legal_registry",
            "delta": delta,
            "reason_zh": f"✅ 已在交通部觀光署合法登記名單（{features.get('matched_legal_name', '')}）",
            "reason_en": f"Verified in Tourism Bureau legal registry ({features.get('matched_legal_name', '')})",
        })
    else:
        delta = -30
        score += delta
        breakdown.append({
            "rule": "legal_registry",
            "delta": delta,
            "reason_zh": "❌ 未在合法旅宿登記名單中",
            "reason_en": "Not found in the official legal lodging registry",
        })

    # ---- Rule 2: 高風險關鍵字 ----
    desc = (features.get("description_text") or "").lower()
    hits = [k for k in HIGH_RISK_KEYWORDS if k.lower() in desc]
    if hits:
        delta = max(-25, -8 * len(hits))
        score += delta
        breakdown.append({
            "rule": "risky_keywords",
            "delta": delta,
            "reason_zh": f"⚠️ 描述含高風險字眼：{', '.join(hits)}",
            "reason_en": f"Description contains high-risk keywords: {', '.join(hits)}",
        })

    # ---- Rule 3: 房東過多 listings ----
    host_count = int(features.get("host_listing_count") or 0)
    if host_count >= 30:
        delta = -25
        score += delta
        breakdown.append({
            "rule": "host_volume",
            "delta": delta,
            "reason_zh": f"⚠️ 同一房東有 {host_count} 間以上掛牌，可能為日租仲介集團",
            "reason_en": f"Host operates {host_count}+ listings — possible illegal rental syndicate",
        })
    elif host_count >= 10:
        delta = -12
        score += delta
        breakdown.append({
            "rule": "host_volume",
            "delta": delta,
            "reason_zh": f"⚠️ 房東持有 {host_count} 間 listings，需留意",
            "reason_en": f"Host has {host_count} listings — please verify",
        })

    # ---- Rule 4: 照片重用 ----
    photo_reuse = int(features.get("photo_reused_count") or 0)
    if photo_reuse >= 1:
        delta = -20
        score += delta
        breakdown.append({
            "rule": "photo_reuse",
            "delta": delta,
            "reason_zh": f"⚠️ 主要照片在他處出現 {photo_reuse} 次（可能為盜圖）",
            "reason_en": f"Main photos appear elsewhere {photo_reuse}× (possible reused stock images)",
        })

    # ---- Rule 5: 評論異常 ----
    review_anom = float(features.get("review_anomaly_score") or 0)
    if review_anom >= 0.7:
        delta = -10
        score += delta
        breakdown.append({
            "rule": "review_anomaly",
            "delta": delta,
            "reason_zh": "⚠️ 評論集中在短時間內（可能刷評）",
            "reason_en": "Reviews cluster in a short time window (possible review manipulation)",
        })

    # ---- Rule 6: 附近替代品 ----
    nearby = int(features.get("nearby_alternatives_count") or 0)
    if nearby > 0:
        delta = min(+8, nearby * 2)
        score += delta
        breakdown.append({
            "rule": "nearby_alternatives",
            "delta": delta,
            "reason_zh": f"💡 附近 1km 內找到 {nearby} 家合法旅宿可替代",
            "reason_en": f"Found {nearby} legal alternatives within 1km",
        })

    # 限制 0~100
    score = max(0, min(100, score))

    # 等級
    if score >= 80:
        level = "high"
        summary_zh = "🟢 高度可信任"
        summary_en = "Highly trustworthy"
    elif score >= 50:
        level = "medium"
        summary_zh = "🟡 中等風險，建議查證"
        summary_en = "Medium risk — verify before booking"
    else:
        level = "low"
        summary_zh = "🔴 高風險！建議改訂合法旅宿"
        summary_en = "HIGH RISK — switch to a legal alternative"

    return {
        "score": score,
        "level": level,
        "summary_zh": summary_zh,
        "summary_en": summary_en,
        "breakdown": breakdown,
    }
