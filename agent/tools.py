"""
Agent 可呼叫的工具集合（純 Python 函式 + OpenAI function-calling schema）

不依賴 LangChain，直接用 OpenAI 官方 SDK 的 function calling，
更穩定、相容性更好。
"""
import json
import sys
import os

# 讓 import 找到上層 modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.lodging_verify import verify_lodging
from core.trust_score import calculate_trust_score
from core.cultural_filter import apply_cultural_filter
from core.recommend import build_recommendation


# ========== 工具實作 ==========

def verify_lodging_tool(query: str) -> str:
    """驗證旅宿合法性，回傳 JSON 字串。"""
    listing_features = verify_lodging(query)
    score_result = calculate_trust_score(listing_features)
    return json.dumps({
        "query": query,
        "trust_score": score_result["score"],
        "level": score_result["level"],
        "summary_zh": score_result["summary_zh"],
        "summary_en": score_result["summary_en"],
        "breakdown": score_result["breakdown"],
        "matched_legal_name": listing_features.get("matched_legal_name"),
        "is_in_legal_registry": listing_features.get("is_in_legal_registry"),
        "nearby_alternatives": listing_features.get("nearby_alternatives", []),
    }, ensure_ascii=False, indent=2)


def cultural_filter_tool(religion: str, district: str = "", category: str = "") -> str:
    """文化禁忌過濾。"""
    result = apply_cultural_filter(
        religion=religion,
        district=district or None,
        category=category or None,
    )
    return json.dumps(result, ensure_ascii=False, indent=2)


def recommend_tool(traveler_profile_json: str, environment_json: str = "") -> str:
    """情境感知推薦。"""
    try:
        profile = json.loads(traveler_profile_json) if traveler_profile_json else {}
    except Exception:
        profile = {}
    try:
        env = json.loads(environment_json) if environment_json else {}
    except Exception:
        env = {}
    rec = build_recommendation(profile, env)
    return json.dumps(rec, ensure_ascii=False, indent=2)


def emergency_sos_tool(user_language: str = "zh-TW", current_address: str = "") -> str:
    """緊急 SOS 流程。"""
    emergency_text = {
        "zh-TW": {
            "header": "🚨 SOS 啟動",
            "calls": [
                {"label": "報警", "number": "110"},
                {"label": "消防/救護", "number": "119"},
                {"label": "市民熱線", "number": "1999"},
                {"label": "外籍人士警政專線", "number": "0800-024-111"},
            ],
            "steps": [
                "1. 系統正在定位您的位置",
                "2. 已準備中文情境說明範本（可一鍵發送給警方）",
                "3. 已搜尋附近 24 小時超商與合法旅店",
                "4. 您可以選擇撥號或前往安全地點",
            ],
        },
        "en": {
            "header": "🚨 SOS Activated",
            "calls": [
                {"label": "Police", "number": "110"},
                {"label": "Fire/Ambulance", "number": "119"},
                {"label": "Citizen Hotline", "number": "1999"},
                {"label": "Foreign Affairs Police", "number": "0800-024-111"},
            ],
            "steps": [
                "1. Locating your position",
                "2. Chinese explanation template prepared (one-tap to send police)",
                "3. Searching nearby 24h convenience stores and legal hotels",
                "4. You can call or navigate to a safe place",
            ],
        },
        "vi": {
            "header": "🚨 SOS đã kích hoạt",
            "calls": [
                {"label": "Cảnh sát", "number": "110"},
                {"label": "Cứu hỏa/Cứu thương", "number": "119"},
                {"label": "Đường dây công dân", "number": "1999"},
                {"label": "Cảnh sát ngoại vụ", "number": "0800-024-111"},
            ],
            "steps": [
                "1. Đang định vị vị trí của bạn",
                "2. Đã chuẩn bị mẫu giải thích tiếng Trung",
                "3. Đang tìm cửa hàng tiện lợi 24h và khách sạn hợp pháp gần nhất",
                "4. Bạn có thể gọi hoặc đến nơi an toàn",
            ],
        },
    }
    payload = emergency_text.get(user_language, emergency_text["en"])
    payload["current_address"] = current_address or "(未提供 / not provided)"
    return json.dumps(payload, ensure_ascii=False, indent=2)


# ========== OpenAI Function Calling Schemas ==========

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "verify_lodging_tool",
            "description": "Verify a Taipei lodging by URL, address, or listing ID. Returns trust score (0-100) with breakdown of why, plus nearby legal alternatives. Use this when user asks about a specific hotel/Airbnb/hostel.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Address, URL, or listing identifier (e.g. '台北市信義區松壽路2號' or 'demo_illegal_001')"
                    }
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cultural_filter_tool",
            "description": "Get culturally-filtered places (Halal, vegetarian, Hindu-friendly, etc.) in Taipei. Use this for travelers with dietary or religious restrictions.",
            "parameters": {
                "type": "object",
                "properties": {
                    "religion": {
                        "type": "string",
                        "enum": ["muslim", "buddhist_veg", "vegan", "hindu", "kosher", "none"],
                        "description": "Religion or dietary type",
                    },
                    "district": {
                        "type": "string",
                        "description": "Optional Taipei district filter (e.g. '大安區')",
                    },
                    "category": {
                        "type": "string",
                        "description": "Optional category: restaurant / mosque / prayer_room / hotel / landmark",
                    },
                },
                "required": ["religion"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "recommend_tool",
            "description": "Build a context-aware itinerary recommendation based on traveler profile and environment. Use when user asks for things to do, where to go, or itinerary suggestions.",
            "parameters": {
                "type": "object",
                "properties": {
                    "traveler_profile_json": {
                        "type": "string",
                        "description": "JSON string of {nationality, religion, interests, budget, duration_hours, language}",
                    },
                    "environment_json": {
                        "type": "string",
                        "description": "Optional JSON string of {weather, time_period, current_district}",
                    },
                },
                "required": ["traveler_profile_json"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "emergency_sos_tool",
            "description": "Trigger emergency SOS protocol. Use when user expresses they feel unsafe, scared, or asks for emergency help.",
            "parameters": {
                "type": "object",
                "properties": {
                    "user_language": {
                        "type": "string",
                        "description": "User's preferred language code (zh-TW / en / vi)",
                    },
                    "current_address": {
                        "type": "string",
                        "description": "User's current address if known",
                    },
                },
                "required": ["user_language"],
            },
        },
    },
]


# 名稱 -> 函式 對照表（用於 dispatch）
TOOL_DISPATCH = {
    "verify_lodging_tool": verify_lodging_tool,
    "cultural_filter_tool": cultural_filter_tool,
    "recommend_tool": recommend_tool,
    "emergency_sos_tool": emergency_sos_tool,
}
