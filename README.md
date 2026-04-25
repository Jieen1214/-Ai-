# 🛡️ Taipei AI Guardian — 台北 AI 守護者

> **2026 YTP 黑客松 · 賽題 A：行旅台北**
> 從安心住宿到在地探索，跨文化旅遊安全 AI Agent

## 📌 一句話介紹

針對東南亞旅客（越南、泰國、印尼）為主的台北 AI 旅遊守護者：**信任分數可解釋、文化禁忌雷達、緊急 SOS**，三招守護國際旅客在台北的每一刻。

## ✨ 四大特色

| # | 特色 | 狀態 |
|---|------|------|
| 1 | 🕌 文化禁忌雷達（Halal / 素食 / 印度教） | ✅ |
| 2 | 📊 可解釋信任分數（Trust Score Explainable AI） | ✅ |
| 3 | 🌐 多語言（中 / 英 / 越） | ✅ |
| 4 | 🚨 緊急 SOS UI（含中文範本可一鍵發送） | ✅ |

## 🚀 快速開始

```bash
# 1) 安裝依賴
pip3 install -r requirements.txt

# 2) 設定 API Key
cp .env.example .env
# 編輯 .env，填入你的 OPENAI_API_KEY

# 3) 初始化合法旅宿資料庫
python3 scrapers/init_db.py

# 4) 啟動
streamlit run app.py
```

## 🏗️ 架構

```
使用者輸入 → Streamlit UI
              ↓
       GuardianAgent (OpenAI Function Calling)
              ↓
   ┌──────────┼──────────┬───────────┐
   ↓          ↓          ↓           ↓
verify_lodging  cultural   recommend  emergency_sos
   │          filter        │           │
   ↓          │             ↓           ↓
SQLite     halal_taipei   themes    多語訊息
合法名單   .csv (30筆)    pool
```

## 📁 檔案結構

```
taipei-ai-guardian/
├── app.py                    # Streamlit 主介面
├── requirements.txt
├── .env.example
├── agent/
│   ├── core.py              # GuardianAgent (OpenAI Function Calling)
│   ├── tools.py             # 4 個工具
│   └── prompts.py           # System Prompt + 情境解析器
├── core/
│   ├── trust_score.py       # 6 條規則的可解釋打分引擎
│   ├── lodging_verify.py    # 合法名單比對 + Haversine 距離
│   ├── cultural_filter.py   # Halal / 素食過濾 + Qibla 方位
│   └── recommend.py         # 7 主題情境感知推薦
├── data/
│   ├── halal_taipei.csv     # 30 筆 Halal/素食地點
│   ├── i18n.json            # 中/英/越三語介面
│   └── legal_lodging.db     # 25 合法 + 3 demo 違法（執行 init_db.py 產生）
└── scrapers/
    ├── init_db.py           # SQLite 初始化 + seed 資料
    └── scrape_legal_lodging.py  # 臺灣旅宿網爬蟲 skeleton
```

## 🎬 Demo 腳本

1. **情境輸入** → 輸入「我是越南背包客，租了一間 Airbnb 但很怪⋯」
2. **旅宿驗證** → 點「Demo: 違法案例」→ 顯示 🔴 23/100，列出 6 條扣分原因
3. **附近合法替代** → 顯示 1km 內 5 家合法旅館
4. **文化禁忌雷達** → 切到 Muslim → 列出清真餐廳 + Qibla 方位 + 禮拜時間
5. **緊急 SOS** → 點按鈕 → 三語警政電話 + 中文範本

## 📝 評分對照表

| 評分項目 | 我們的做法 |
|---------|-----------|
| 創新性 | 可解釋 Trust Score（業界少見） + Qibla 方位 + 跨文化類比 |
| 實用性 | 4 個工具 + 真實合法名單 + 三語切換 |
| 完整度 | UI / Agent / 規則引擎 / 資料層 全到位 |
| 商業潛力 | 可串交通部觀光署 API、向旅遊局/航空公司販售 |

## 🔧 技術棧

- Streamlit（UI）
- OpenAI Function Calling（Agent，無 LangChain）
- SQLite（合法旅宿名單）
- Pandas / CSV（文化禁忌資料）
- 自製規則引擎（Trust Score）

---

**Made for YTP 2026 Hackathon · Topic A**
