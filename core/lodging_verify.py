"""
旅宿驗證模組 — 比對使用者輸入與合法旅宿登記資料庫。

支援：
- 地址查詢（含全形/半形、台/臺自動轉換）
- 模糊比對
- 找附近 1km 內的合法旅宿（Haversine）
- Demo 假違法案例（給評審看的對照組）
"""
import math
import os
import re
import sqlite3
from typing import Dict, Any, List, Optional


DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "legal_lodging.db")


def normalize_address(addr: str) -> str:
    """地址正規化：全形→半形、臺→台、移除多餘空白。"""
    if not addr:
        return ""
    # 全形數字 → 半形
    full = "０１２３４５６７８９"
    half = "0123456789"
    trans = str.maketrans(full, half)
    addr = addr.translate(trans)
    # 臺 → 台
    addr = addr.replace("臺", "台")
    # 多餘空白
    addr = re.sub(r"\s+", "", addr)
    return addr.strip()


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """兩點之間球面距離（km）。"""
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlng / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def _connect() -> Optional[sqlite3.Connection]:
    if not os.path.exists(DB_PATH):
        return None
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def lookup_by_address(addr: str) -> Optional[Dict[str, Any]]:
    """模糊比對地址，回傳第一筆合法登記紀錄或 None。"""
    conn = _connect()
    if conn is None:
        return None
    norm = normalize_address(addr)
    cur = conn.cursor()
    # 取所有合法名單，做包含比對（避免 SQLite LIKE 對中文反應不穩）
    cur.execute("SELECT * FROM legal_lodging")
    rows = cur.fetchall()
    conn.close()
    for r in rows:
        legal_addr = normalize_address(r["address"] or "")
        if not legal_addr:
            continue
        if legal_addr in norm or norm in legal_addr:
            return dict(r)
        # 退一步：地址前 12 字相同
        if len(norm) >= 12 and len(legal_addr) >= 12 and norm[:12] == legal_addr[:12]:
            return dict(r)
    return None


def get_demo_illegal_listing(query: str) -> Optional[Dict[str, Any]]:
    """從 demo_illegal_listings 表撈一筆，給展示用。"""
    conn = _connect()
    if conn is None:
        return None
    cur = conn.cursor()
    cur.execute("SELECT * FROM demo_illegal_listings WHERE listing_id = ? OR address LIKE ?",
                (query, f"%{normalize_address(query)}%"))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


def find_nearby_legal(lat: float, lng: float, radius_km: float = 1.0) -> List[Dict[str, Any]]:
    """找半徑內的合法旅宿。"""
    conn = _connect()
    if conn is None:
        return []
    cur = conn.cursor()
    cur.execute("SELECT * FROM legal_lodging")
    rows = cur.fetchall()
    conn.close()
    results = []
    for r in rows:
        try:
            d = haversine_km(lat, lng, float(r["lat"]), float(r["lng"]))
        except Exception:
            continue
        if d <= radius_km:
            item = dict(r)
            item["distance_km"] = round(d, 2)
            results.append(item)
    results.sort(key=lambda x: x["distance_km"])
    return results[:5]


def verify_lodging(query: str) -> Dict[str, Any]:
    """
    主進入點：給一個 URL/地址/listing_id，回傳特徵 dict 給 trust_score 用。
    """
    query = (query or "").strip()
    features: Dict[str, Any] = {
        "query": query,
        "is_in_legal_registry": False,
        "matched_legal_name": None,
        "description_text": query,
        "host_listing_count": 0,
        "photo_reused_count": 0,
        "review_anomaly_score": 0.0,
        "nearby_alternatives_count": 0,
        "nearby_alternatives": [],
        "lat": None,
        "lng": None,
    }

    # 1) 是 demo illegal listing 嗎？
    demo = get_demo_illegal_listing(query)
    if demo:
        features.update({
            "is_in_legal_registry": False,
            "description_text": demo.get("description") or query,
            "host_listing_count": demo.get("host_listing_count") or 0,
            "photo_reused_count": demo.get("photo_reused_count") or 0,
            "review_anomaly_score": demo.get("review_anomaly_score") or 0.0,
            "lat": demo.get("lat"),
            "lng": demo.get("lng"),
        })
    else:
        # 2) 嘗試在合法名單比對地址
        match = lookup_by_address(query)
        if match:
            features.update({
                "is_in_legal_registry": True,
                "matched_legal_name": match.get("name"),
                "description_text": (match.get("name") or "") + " " + (match.get("address") or ""),
                "lat": match.get("lat"),
                "lng": match.get("lng"),
            })

    # 3) 找附近替代
    if features.get("lat") and features.get("lng"):
        nearby = find_nearby_legal(float(features["lat"]), float(features["lng"]), radius_km=1.0)
        # 排除自己
        if features.get("matched_legal_name"):
            nearby = [n for n in nearby if n.get("name") != features["matched_legal_name"]]
        features["nearby_alternatives"] = nearby
        features["nearby_alternatives_count"] = len(nearby)

    return features
