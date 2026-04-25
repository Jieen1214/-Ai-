"""
文化禁忌過濾器 — 載入 halal_taipei.csv，依宗教/飲食條件回傳場所清單。

重點：
- Muslim：優先 certified Halal > halal-friendly > vegetarian
- 附上禮拜時間（簡化版，固定 5 時段）+ 朝向麥加 Qibla 角度（用台北經緯度算）
- Buddhist veg / Vegan：篩 vegetarian_friendly
- Hindu / Kosher：先用 vegetarian + 註記
"""
import csv
import math
import os
from datetime import datetime
from typing import Dict, Any, List, Optional


CSV_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "halal_taipei.csv")

# 麥加經緯度
MECCA_LAT = 21.4225
MECCA_LNG = 39.8262
# 台北市中心約略
TAIPEI_LAT = 25.0330
TAIPEI_LNG = 121.5654


def load_csv() -> List[Dict[str, Any]]:
    if not os.path.exists(CSV_PATH):
        return []
    rows = []
    with open(CSV_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            try:
                r["lat"] = float(r["lat"])
                r["lng"] = float(r["lng"])
            except Exception:
                continue
            rows.append(r)
    return rows


def qibla_bearing(lat: float, lng: float) -> float:
    """從某點朝向麥加的方位角（degrees from North, clockwise）。"""
    lat1 = math.radians(lat)
    lat2 = math.radians(MECCA_LAT)
    dlng = math.radians(MECCA_LNG - lng)
    x = math.sin(dlng) * math.cos(lat2)
    y = (math.cos(lat1) * math.sin(lat2)
         - math.sin(lat1) * math.cos(lat2) * math.cos(dlng))
    bearing = math.degrees(math.atan2(x, y))
    return round((bearing + 360) % 360, 1)


def get_prayer_times_today() -> Dict[str, str]:
    """簡化版：回傳台北今日五時禮拜的概略時間（demo 用）。"""
    # 實務應呼叫 Aladhan API；這裡先寫近似值給 hackathon demo
    today = datetime.now().strftime("%Y-%m-%d")
    return {
        "date": today,
        "Fajr": "04:30",
        "Dhuhr": "12:10",
        "Asr": "15:35",
        "Maghrib": "18:25",
        "Isha": "19:45",
        "note_zh": "* 此為近似值，實際請參考清真寺公告",
        "note_en": "* Approximate times — see local mosque for exact schedule",
    }


def filter_for_muslim(rows: List[Dict[str, Any]],
                     district: Optional[str] = None,
                     category: Optional[str] = None) -> Dict[str, Any]:
    out = []
    for r in rows:
        if district and r.get("district") != district:
            continue
        if category and r.get("category") != category:
            continue
        halal = (r.get("halal_level") or "").lower()
        if halal in ("certified", "halal-friendly", "partial"):
            out.append(r)
        elif r.get("category") in ("mosque", "prayer_room"):
            out.append(r)
    # 排序：certified > halal-friendly > partial
    rank = {"certified": 0, "halal-friendly": 1, "partial": 2}
    out.sort(key=lambda x: rank.get((x.get("halal_level") or "").lower(), 9))
    return {
        "religion": "muslim",
        "places": out,
        "prayer_times": get_prayer_times_today(),
        "qibla_bearing_from_taipei": qibla_bearing(TAIPEI_LAT, TAIPEI_LNG),
        "tips_zh": [
            "🕌 用餐前可詢問是否含豬油 / 酒料理（華語：『有沒有用豬油或酒？』）",
            "🍜 路邊攤食材常含豬骨高湯，留意湯底",
            "📍 台北清真寺（大安區新生南路二段 62 號）為主要禮拜地點",
        ],
        "tips_en": [
            "Ask 'no pork, no alcohol?' before ordering at Taiwanese eateries",
            "Many street-food broths use pork bones — verify",
            "Taipei Grand Mosque on Xinsheng S. Rd. is the main prayer venue",
        ],
    }


def filter_for_vegetarian(rows: List[Dict[str, Any]],
                          strict_vegan: bool = False,
                          district: Optional[str] = None) -> Dict[str, Any]:
    out = []
    for r in rows:
        if district and r.get("district") != district:
            continue
        veg = (r.get("vegetarian_friendly") or "").lower()
        if strict_vegan:
            if veg == "vegan":
                out.append(r)
        else:
            if veg in ("vegan", "lacto-ovo", "buddhist", "yes"):
                out.append(r)
    return {
        "religion": "vegan" if strict_vegan else "buddhist_veg",
        "places": out,
        "tips_zh": [
            "🌱 台灣『素食』普遍含蛋奶；嚴格純素請說『純素 (vegan)』",
            "🍵 素食店多集中於大安區、文山區",
        ],
        "tips_en": [
            "Taiwanese '素食' usually includes egg/dairy; say 'vegan (純素)' for strict",
            "Veg restaurants concentrate in Da'an and Wenshan districts",
        ],
    }


def apply_cultural_filter(religion: str = "none",
                          district: Optional[str] = None,
                          category: Optional[str] = None) -> Dict[str, Any]:
    """主進入點。"""
    rows = load_csv()
    religion = (religion or "none").lower()
    if religion == "muslim":
        return filter_for_muslim(rows, district=district, category=category)
    if religion in ("buddhist_veg", "buddhist", "veg"):
        return filter_for_vegetarian(rows, strict_vegan=False, district=district)
    if religion == "vegan":
        return filter_for_vegetarian(rows, strict_vegan=True, district=district)
    if religion == "hindu":
        result = filter_for_vegetarian(rows, strict_vegan=False, district=district)
        result["religion"] = "hindu"
        result["tips_zh"] = ["🙏 印度教徒避牛肉；建議優先選素食或海鮮店", "🪔 大安區有部分印度餐廳"]
        result["tips_en"] = ["No beef; prefer veg or seafood places", "Some Indian restaurants in Da'an district"]
        return result
    if religion == "kosher":
        return {
            "religion": "kosher",
            "places": [r for r in rows if (r.get("vegetarian_friendly") or "").lower() == "vegan"],
            "tips_zh": ["🕍 台北沒有獲認證 Kosher 餐廳；建議純素 + 自備包裝食品"],
            "tips_en": ["No Kosher-certified restaurants in Taipei; vegan + sealed packaged foods recommended"],
        }
    # none / unknown
    return {
        "religion": "none",
        "places": rows[:10],
        "tips_zh": [],
        "tips_en": [],
    }
