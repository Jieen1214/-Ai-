"""
Taipei AI Guardian — Streamlit 主介面。

執行：streamlit run app.py
"""
import json
import os
import sys

import streamlit as st

# 確保 modules 找得到
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agent.core import GuardianAgent, parse_scenario
from core.lodging_verify import verify_lodging
from core.trust_score import calculate_trust_score
from core.cultural_filter import apply_cultural_filter


# ---------- 初始化 ----------

st.set_page_config(
    page_title="Taipei AI Guardian",
    page_icon="🛡️",
    layout="wide",
)

I18N_PATH = os.path.join(os.path.dirname(__file__), "data", "i18n.json")


@st.cache_data
def load_i18n():
    with open(I18N_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


I18N = load_i18n()


@st.cache_resource
def get_agent():
    try:
        return GuardianAgent()
    except Exception as e:
        st.error(f"⚠️ Agent init failed: {e}")
        return None


# ---------- Session state ----------

if "lang" not in st.session_state:
    st.session_state.lang = "zh-TW"
if "chat" not in st.session_state:
    st.session_state.chat = []  # [{role, content}]
if "tool_log" not in st.session_state:
    st.session_state.tool_log = []
if "verify_result" not in st.session_state:
    st.session_state.verify_result = None


def t(key, default=""):
    """i18n helper."""
    return I18N.get(st.session_state.lang, {}).get(key, default or key)


# ---------- 側欄 ----------

with st.sidebar:
    st.title("🛡️ " + t("app_title"))
    st.caption(t("app_subtitle"))

    st.divider()
    st.subheader(t("sidebar_profile"))

    # 語言
    lang = st.selectbox(
        t("language_label"),
        options=["zh-TW", "en", "vi"],
        index=["zh-TW", "en", "vi"].index(st.session_state.lang),
    )
    if lang != st.session_state.lang:
        st.session_state.lang = lang
        st.rerun()

    nationality = st.selectbox(
        t("nationality_label"),
        options=["VN", "TH", "ID", "PH", "MY", "JP", "KR", "US", "Other"],
    )

    religion_opts = I18N.get(st.session_state.lang, {}).get("religion_options", {})
    religion = st.selectbox(
        t("religion_label"),
        options=list(religion_opts.keys()),
        format_func=lambda k: religion_opts.get(k, k),
    )

    duration = st.slider(t("duration_label"), 1, 24, 6)

    interests = st.multiselect(
        t("interests_label"),
        options=["night_food", "alley_culture", "indoor_museum", "shopping",
                 "family_kids", "hidden_gems", "history", "photography"],
        default=["night_food", "hidden_gems"],
    )

    st.divider()
    sos_clicked = st.button(t("sos_button"), type="primary", use_container_width=True)


# ---------- 主畫面 ----------

st.title("🛡️ " + t("app_title"))
st.caption(t("app_subtitle"))

# SOS 觸發
if sos_clicked:
    from agent.tools import emergency_sos_tool
    sos_result = emergency_sos_tool(user_language=st.session_state.lang)
    sos_data = json.loads(sos_result)
    st.error(sos_data.get("header"))
    cols = st.columns(len(sos_data.get("calls", [])))
    for c, call in zip(cols, sos_data.get("calls", [])):
        c.metric(call["label"], call["number"])
    for step in sos_data.get("steps", []):
        st.write(step)

# 情境輸入
with st.expander("📝 " + t("scenario_input"), expanded=False):
    scenario_text = st.text_area(
        " ",
        placeholder=t("scenario_placeholder"),
        height=100,
        label_visibility="collapsed",
    )
    if st.button("🔍 解析情境 / Parse"):
        if scenario_text.strip():
            with st.spinner("Parsing..."):
                parsed = parse_scenario(scenario_text)
            st.json(parsed)
        else:
            st.warning("請輸入情境描述")

st.divider()

# 兩欄：左 - 旅宿驗證 + 聊天，右 - 工具紀錄
col_main, col_side = st.columns([2, 1])

with col_main:
    # 旅宿驗證
    st.subheader(t("verify_section"))
    verify_query = st.text_input(
        " ",
        placeholder=t("verify_input_placeholder"),
        label_visibility="collapsed",
        key="verify_input",
    )
    cverify1, cverify2, cverify3 = st.columns([1, 1, 1])
    if cverify1.button(t("verify_button")):
        if verify_query.strip():
            with st.spinner("Verifying..."):
                features = verify_lodging(verify_query)
                score = calculate_trust_score(features)
            st.session_state.verify_result = {
                "query": verify_query,
                "features": features,
                "score": score,
            }
    if cverify2.button("Demo: 違法案例"):
        with st.spinner("Loading demo..."):
            features = verify_lodging("demo_illegal_001")
            score = calculate_trust_score(features)
        st.session_state.verify_result = {
            "query": "demo_illegal_001",
            "features": features,
            "score": score,
        }
    if cverify3.button("Demo: 合法旅館"):
        with st.spinner("Loading demo..."):
            features = verify_lodging("台北市信義區松壽路2號")
            score = calculate_trust_score(features)
        st.session_state.verify_result = {
            "query": "台北市信義區松壽路2號",
            "features": features,
            "score": score,
        }

    # 顯示驗證結果
    if st.session_state.verify_result:
        vr = st.session_state.verify_result
        score = vr["score"]
        features = vr["features"]

        # 分數視覺化
        score_color = {"high": "🟢", "medium": "🟡", "low": "🔴"}.get(score["level"], "⚪")
        st.markdown(f"### {score_color} {t('trust_score_label')}: **{score['score']}/100**")
        if st.session_state.lang.startswith("zh"):
            st.markdown(f"**{score['summary_zh']}**")
        else:
            st.markdown(f"**{score['summary_en']}**")
        st.progress(score["score"] / 100)

        # Breakdown
        with st.expander("📊 " + t("trust_breakdown_label"), expanded=True):
            for b in score["breakdown"]:
                delta_str = f"+{b['delta']}" if b["delta"] >= 0 else str(b["delta"])
                if st.session_state.lang.startswith("zh"):
                    st.markdown(f"- **{delta_str}**　{b['reason_zh']}")
                else:
                    st.markdown(f"- **{delta_str}**　{b['reason_en']}")

        # 附近合法替代
        nearby = features.get("nearby_alternatives", [])
        if nearby:
            st.markdown("### 📍 " + t("nearby_alternatives"))
            for n in nearby[:5]:
                st.markdown(
                    f"- **{n.get('name')}** ({n.get('type', '')})　"
                    f"{n.get('distance_km', 0)} km　— {n.get('address', '')}"
                )

    st.divider()

    # 聊天
    st.subheader(t("chat_section"))
    for msg in st.session_state.chat:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_msg = st.chat_input(t("chat_placeholder"))
    if user_msg:
        st.session_state.chat.append({"role": "user", "content": user_msg})
        with st.chat_message("user"):
            st.markdown(user_msg)

        agent = get_agent()
        if agent is None:
            with st.chat_message("assistant"):
                st.error("Agent not available. Check OPENAI_API_KEY in .env")
        else:
            # 把 profile 與 lang 注入到輸入
            profile_hint = (
                f"\n\n[Traveler profile: nationality={nationality}, religion={religion}, "
                f"interests={interests}, duration_hours={duration}, language={st.session_state.lang}]"
            )
            full_input = user_msg + profile_hint
            chat_history = [
                {"role": m["role"], "content": m["content"]}
                for m in st.session_state.chat[:-1]
            ]
            with st.chat_message("assistant"):
                with st.spinner("Thinking..."):
                    try:
                        result = agent.invoke({
                            "input": full_input,
                            "chat_history": chat_history,
                        })
                        output = result.get("output", "")
                        steps = result.get("intermediate_steps", [])
                    except Exception as e:
                        output = f"⚠️ Error: {e}"
                        steps = []
                st.markdown(output)
                # 紀錄
                st.session_state.chat.append({"role": "assistant", "content": output})
                for action, obs in steps:
                    st.session_state.tool_log.append({
                        "tool": getattr(action, "tool", "?"),
                        "input": getattr(action, "tool_input", {}),
                        "output_preview": (obs or "")[:200],
                    })


with col_side:
    st.subheader(t("tools_log"))
    if not st.session_state.tool_log:
        st.caption("No tool calls yet")
    else:
        for log in reversed(st.session_state.tool_log[-8:]):
            with st.expander(f"🔧 {log['tool']}", expanded=False):
                st.json(log["input"])
                st.code(log["output_preview"], language="json")

    st.divider()
    st.subheader(t("benefits_title"))
    for b in t("benefits", []) or []:
        st.markdown(f"- ✅ {b}")
