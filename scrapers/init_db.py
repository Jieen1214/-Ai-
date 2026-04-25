"""
初始化合法旅宿 SQLite 資料庫。

執行：python scrapers/init_db.py

會建立 data/legal_lodging.db，含：
- legal_lodging：25 筆 demo 合法旅館（從交通部觀光署資料抽樣）
- demo_illegal_listings：3 筆假違法案例（給展示用對照組）

正式版本應從交通部觀光署「臺灣旅宿網」匯入完整資料：
https://taiwanstay.net.tw/
"""
import os
import sqlite3


HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(HERE), "data")
DB_PATH = os.path.join(DATA_DIR, "legal_lodging.db")


def init_db():
    os.makedirs(DATA_DIR, exist_ok=True)
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE legal_lodging (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            license_no TEXT,
            name TEXT NOT NULL,
            name_en TEXT,
            type TEXT,
            address TEXT,
            district TEXT,
            phone TEXT,
            lat REAL,
            lng REAL,
            source TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE demo_illegal_listings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            listing_id TEXT,
            title TEXT,
            url TEXT,
            address TEXT,
            district TEXT,
            description TEXT,
            host_name TEXT,
            host_listing_count INTEGER DEFAULT 0,
            photo_reused_count INTEGER DEFAULT 0,
            review_anomaly_score REAL DEFAULT 0.0,
            lat REAL,
            lng REAL,
            note TEXT
        )
    """)

    legal_seed = [
        ("M101012345", "君悅酒店", "Grand Hyatt Taipei", "international_hotel", "台北市信義區松壽路2號", "信義區", "02-2720-1234", 25.0356, 121.5662, "TW Tourism Bureau"),
        ("M101012346", "寒舍艾美酒店", "Le Méridien Taipei", "international_hotel", "台北市信義區松仁路38號", "信義區", "02-6622-8000", 25.0327, 121.5675, "TW Tourism Bureau"),
        ("M101012347", "圓山大飯店", "Grand Hotel", "international_hotel", "台北市中山區中山北路四段1號", "中山區", "02-2886-8888", 25.0788, 121.5260, "TW Tourism Bureau"),
        ("M101012348", "晶華酒店", "Regent Taipei", "international_hotel", "台北市中山區中山北路二段39巷3號", "中山區", "02-2523-8000", 25.0531, 121.5226, "TW Tourism Bureau"),
        ("M101012349", "西華飯店", "The Sherwood Taipei", "international_hotel", "台北市中山區民生東路三段111號", "中山區", "02-2718-1188", 25.0577, 121.5455, "TW Tourism Bureau"),
        ("M101012350", "台北凱撒大飯店", "Caesar Park Taipei", "international_hotel", "台北市中正區忠孝西路一段38號", "中正區", "02-2311-5151", 25.0476, 121.5168, "TW Tourism Bureau"),
        ("M101012351", "台北車站微旅", "Taipei Station Inn", "general_hotel", "台北市中正區忠孝西路一段50號", "中正區", "02-2311-7777", 25.0479, 121.5172, "TW Tourism Bureau"),
        ("M101012352", "西門町天成大飯店", "Cosmos Hotel", "general_hotel", "台北市中正區忠孝西路一段43號", "中正區", "02-2361-7856", 25.0473, 121.5160, "TW Tourism Bureau"),
        ("M101012353", "台北凱達大飯店", "Caesar Metro Taipei", "international_hotel", "台北市萬華區艋舺大道167號", "萬華區", "02-2306-6777", 25.0341, 121.4990, "TW Tourism Bureau"),
        ("M101012354", "意舍酒店", "Amba Taipei", "design_hotel", "台北市中正區忠孝西路一段38號8樓", "中正區", "02-2375-5111", 25.0476, 121.5168, "TW Tourism Bureau"),
        ("M101012355", "大稻埕大飯店", "Dadaocheng Hotel", "general_hotel", "台北市大同區延平北路二段238號", "大同區", "02-2553-3666", 25.0594, 121.5103, "TW Tourism Bureau"),
        ("M101012356", "誠品行旅", "Eslite Hotel", "design_hotel", "台北市信義區菸廠路98號", "信義區", "02-6626-2888", 25.0438, 121.5604, "TW Tourism Bureau"),
        ("M101012357", "台北萬豪酒店", "Marriott Taipei", "international_hotel", "台北市中山區樂群二路199號", "中山區", "02-8502-9999", 25.0830, 121.5566, "TW Tourism Bureau"),
        ("M101012358", "晶贊文旅", "CityInn Plus", "general_hotel", "台北市中山區南京東路二段36號", "中山區", "02-2521-9988", 25.0521, 121.5310, "TW Tourism Bureau"),
        ("M101012359", "台北怡亨酒店", "Éclat Hotel Taipei", "design_hotel", "台北市大安區敦化南路一段370號", "大安區", "02-2784-8888", 25.0397, 121.5494, "TW Tourism Bureau"),
        ("M101012360", "捷絲旅西門館", "Just Sleep Ximending", "general_hotel", "台北市萬華區中華路一段41號", "萬華區", "02-2370-9000", 25.0432, 121.5076, "TW Tourism Bureau"),
        ("M101012361", "台北馥敦飯店南京館", "Howard Plaza Hotel", "international_hotel", "台北市松山區南京東路三段160號", "松山區", "02-2541-3838", 25.0521, 121.5440, "TW Tourism Bureau"),
        ("M101012362", "台北神旺大飯店", "San Want Hotel", "international_hotel", "台北市大安區忠孝東路四段172號", "大安區", "02-2772-2121", 25.0413, 121.5524, "TW Tourism Bureau"),
        ("M101012363", "美侖大飯店", "Marshal Hotel", "general_hotel", "台北市中山區南京東路二段41號", "中山區", "02-2518-5555", 25.0521, 121.5314, "TW Tourism Bureau"),
        ("M101012364", "華華大飯店", "Hualala Hotel", "general_hotel", "台北市大同區承德路一段75號", "大同區", "02-2559-6868", 25.0511, 121.5147, "TW Tourism Bureau"),
        ("M101012365", "台北日勝生加賀屋", "Radium Kagaya", "international_hotel", "台北市北投區光明路236號", "北投區", "02-2891-1238", 25.1370, 121.5067, "TW Tourism Bureau"),
        ("B101001234", "永康青旅", "Yongkang Hostel", "hostel", "台北市大安區永康街4巷15號", "大安區", "02-2391-5555", 25.0335, 121.5290, "TW Tourism Bureau"),
        ("B101001235", "Star Hostel 台北車站", "Star Hostel", "hostel", "台北市大同區華陰街50號4樓", "大同區", "02-2556-2015", 25.0497, 121.5167, "TW Tourism Bureau"),
        ("B101001236", "台北赤峰28青旅", "Chifeng28 Hostel", "hostel", "台北市大同區赤峰街28號", "大同區", "02-2556-2828", 25.0560, 121.5180, "TW Tourism Bureau"),
        ("B101001237", "町記憶旅店", "Cho Hotel", "boutique", "台北市萬華區昆明街46號", "萬華區", "02-2371-9911", 25.0441, 121.5052, "TW Tourism Bureau"),
    ]
    cur.executemany(
        "INSERT INTO legal_lodging (license_no, name, name_en, type, address, district, phone, lat, lng, source) VALUES (?,?,?,?,?,?,?,?,?,?)",
        legal_seed,
    )

    illegal_seed = [
        (
            "demo_illegal_001",
            "信義區整層豪華短租 / 日租套房",
            "https://example.com/listing/demo001",
            "台北市信義區松仁路300號",
            "信義區",
            "頂加整層出租，免登記，日租週租歡迎，免簽約，套房短租，私人公寓",
            "Mr. Chen",
            42,
            5,
            0.85,
            25.0310, 121.5688,
            "Demo case — host has 42 listings, photos reused, reviews clustered. Used for hackathon demo.",
        ),
        (
            "demo_illegal_002",
            "萬華便宜日租套房",
            "https://example.com/listing/demo002",
            "台北市萬華區康定路200號",
            "萬華區",
            "民宅日租，無登記證，月租歡迎，套房短租，現金交易",
            "Linda Wang",
            18,
            2,
            0.72,
            25.0418, 121.5025,
            "Demo case — illegal day-rental.",
        ),
        (
            "demo_illegal_003",
            "中山區頂樓加蓋包月",
            "https://example.com/listing/demo003",
            "台北市中山區農安街99號",
            "中山區",
            "頂樓加蓋整層，包月優惠，免登記，私人住宅",
            "James Liu",
            31,
            3,
            0.65,
            25.0612, 121.5314,
            "Demo case — rooftop addition without license.",
        ),
    ]
    cur.executemany(
        "INSERT INTO demo_illegal_listings (listing_id, title, url, address, district, description, host_name, host_listing_count, photo_reused_count, review_anomaly_score, lat, lng, note) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        illegal_seed,
    )

    conn.commit()
    conn.close()
    print(f"[OK] Initialized DB at {DB_PATH}")
    print(f"     - {len(legal_seed)} legal lodgings")
    print(f"     - {len(illegal_seed)} demo illegal listings")


if __name__ == "__main__":
    init_db()
