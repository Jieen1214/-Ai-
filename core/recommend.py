"""
情境感知推薦引擎 — 結合旅人 profile + 環境（天氣、時段、地區）給行程建議。

不寫死答案：依 profile.interests + environment 的組合動態挑主題。
"""
from typing import Dict, Any, List

from .cultural_filter import apply_cultural_filter


# 主題池：每個主題定義 -> 適合條件 + 範例地點
THEME_POOL = [
    {
        "id": "night_food",
        "name_zh": "夜市美食巡禮",
        "name_en": "Night Market Food Crawl",
        "good_weather": ["clear", "cloudy", "rain"],
        "good_time": ["evening", "night"],
        "tags": ["night_food", "hidden_gems"],
        "spots_zh": ["饒河街夜市", "寧夏夜市", "通化街夜市"],
        "spots_en": ["Raohe Night Market", "Ningxia Night Market", "Tonghua Night Market"],
        "duration_h": 2.5,
    },
    {
        "id": "alley_culture",
        "name_zh": "巷弄文青散步",
        "name_en": "Alleyway Culture Walk",
        "good_weather": ["clear", "cloudy"],
        "good_time": ["afternoon", "evening"],
        "tags": ["alley_culture", "hidden_gems", "photography"],
        "spots_zh": ["溫州街老巷", "赤峰街", "民生社區"],
        "spots_en": ["Wenzhou St. alleys", "Chifeng St.", "Minsheng Community"],
        "duration_h": 2.0,
    },
    {
        "id": "indoor_museum",
        "name_zh": "室內博物館 / 美術館",
        "name_en": "Indoor Museum / Gallery",
        "good_weather": ["rain", "typhoon", "hot", "cloudy", "clear"],
        "good_time": ["morning", "afternoon"],
        "tags": ["indoor_museum", "history"],
        "spots_zh": ["故宮博物院", "北師美術館", "台北當代藝術館"],
        "spots_en": ["National Palace Museum", "MoNTUE", "MOCA Taipei"],
        "duration_h": 3.0,
    },
    {
        "id": "shopping",
        "name_zh": "購物行程",
        "name_en": "Shopping",
        "good_weather": ["rain", "hot", "cloudy", "clear"],
        "good_time": ["afternoon", "evening"],
        "tags": ["shopping"],
        "spots_zh": ["信義商圈", "西門町", "微風南山"],
        "spots_en": ["Xinyi District malls", "Ximending", "Breeze Nanshan"],
        "duration_h": 2.5,
    },
    {
        "id": "family_kids",
        "name_zh": "親子友善景點",
        "name_en": "Family / Kids Friendly",
        "good_weather": ["clear", "cloudy"],
        "good_time": ["morning", "afternoon"],
        "tags": ["family_kids"],
        "spots_zh": ["台北市立動物園 + 貓空纜車", "兒童新樂園", "天文科學教育館"],
        "spots_en": ["Taipei Zoo + Maokong Gondola", "Taipei Children's Amusement Park", "Astronomy Museum"],
        "duration_h": 4.0,
    },
    {
        "id": "hidden_gems",
        "name_zh": "在地人推薦秘境",
        "name_en": "Local Hidden Gems",
        "good_weather": ["clear", "cloudy"],
        "good_time": ["morning", "afternoon", "evening"],
        "tags": ["hidden_gems", "alley_culture"],
        "spots_zh": ["寶藏巖國際藝術村", "剝皮寮歷史街區", "URS27W 城市再生基地"],
        "spots_en": ["Treasure Hill Artist Village", "Bopiliao Historic Block", "URS27W"],
        "duration_h": 2.0,
    },
    {
        "id": "history",
        "name_zh": "歷史古蹟漫遊",
        "name_en": "Historic Sites",
        "good_weather": ["clear", "cloudy"],
        "good_time": ["morning", "afternoon"],
        "tags": ["history", "indoor_museum"],
        "spots_zh": ["大稻埕", "中正紀念堂", "艋舺龍山寺"],
        "spots_en": ["Dadaocheng", "CKS Memorial Hall", "Bangka Lungshan Temple"],
        "duration_h": 3.0,
    },
]


def filter_themes(profile: Dict[str, Any], env: Dict[str, Any]) -> List[Dict[str, Any]]:
    weather = (env.get("weather") or "clear").lower()
    time_period = (env.get("time_period") or "afternoon").lower()
    interests = set([i.lower() for i in (profile.get("interests") or [])])
    has_kids = profile.get("has_kids") or profile.get("party") == "family"

    matched = []
    for theme in THEME_POOL:
        if weather not in theme["good_weather"]:
            continue
        if time_period not in theme["good_time"]:
            continue
        # interests 匹配（有交集就加分）
        overlap = interests & set(theme["tags"])
        score = len(overlap)
        if has_kids and "family_kids" in theme["tags"]:
            score += 3
        if score == 0 and interests:
            # 使用者有指定興趣但這主題沒有交集，跳過
            continue
        matched.append({"theme": theme, "score": score})
    matched.sort(key=lambda x: -x["score"])
    return [m["theme"] for m in matched]


def build_recommendation(profile: Dict[str, Any], env: Dict[str, Any]) -> Dict[str, Any]:
    """
    profile: {nationality, religion, interests, budget, duration_hours, language, party, has_kids}
    env: {weather, time_period, current_district}
    """
    duration = float(profile.get("duration_hours") or 4)
    language = profile.get("language") or "zh-TW"

    themes = filter_themes(profile, env or {})
    if not themes:
        # fallback：用使用者第一個 interest 直接挑主題
        themes = THEME_POOL[:3]

    # 把總時數塞進主題（按時長排）
    plan = []
    used = 0.0
    for t in themes:
        if used + t["duration_h"] > duration + 0.5:
            continue
        plan.append({
            "id": t["id"],
            "name_zh": t["name_zh"],
            "name_en": t["name_en"],
            "duration_h": t["duration_h"],
            "spots": t["spots_zh"] if language.startswith("zh") else t["spots_en"],
        })
        used += t["duration_h"]
        if used >= duration - 0.5:
            break

    # 文化過濾（食物部分另外給）
    religion = (profile.get("religion") or "none").lower()
    cultural = apply_cultural_filter(
        religion=religion,
        district=env.get("current_district") if env else None,
    ) if religion != "none" else {"places": []}

    food_picks = []
    for r in (cultural.get("places") or [])[:3]:
        food_picks.append({
            "name": r.get("name") if language.startswith("zh") else (r.get("name_en") or r.get("name")),
            "category": r.get("category"),
            "address": r.get("address"),
            "halal_level": r.get("halal_level"),
        })

    return {
        "language": language,
        "duration_hours": duration,
        "weather": env.get("weather") if env else None,
        "time_period": env.get("time_period") if env else None,
        "themes": plan,
        "food_picks": food_picks,
        "cultural_tips": (cultural.get("tips_zh") if language.startswith("zh") else cultural.get("tips_en")) or [],
        "narrative_zh": _narrative(plan, food_picks, lang="zh"),
        "narrative_en": _narrative(plan, food_picks, lang="en"),
    }


def _narrative(plan: List[Dict[str, Any]], food: List[Dict[str, Any]], lang: str = "zh") -> str:
    if lang.startswith("zh"):
        if not plan:
            return "目前沒有合適的行程建議，請調整興趣或時段。"
        s = "建議行程：\n"
        for i, p in enumerate(plan, 1):
            s += f"{i}. {p['name_zh']}（約 {p['duration_h']:.1f} 小時）— {', '.join(p['spots'][:2])}\n"
        if food:
            s += "\n餐飲建議：\n"
            for f in food:
                s += f"• {f['name']}（{f['category']}）\n"
        return s
    else:
        if not plan:
            return "No suitable plan found — adjust interests or time."
        s = "Suggested plan:\n"
        for i, p in enumerate(plan, 1):
            s += f"{i}. {p['name_en']} (~{p['duration_h']:.1f}h) — {', '.join(p['spots'][:2])}\n"
        if food:
            s += "\nFood picks:\n"
            for f in food:
                s += f"• {f['name']} ({f['category']})\n"
        return s
