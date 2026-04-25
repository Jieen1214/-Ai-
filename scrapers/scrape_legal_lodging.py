"""
從交通部觀光署「臺灣旅宿網」抓取合法旅宿登記資料的 skeleton。

⚠️ 黑客松 demo 階段先用 init_db.py 寫死的 25 筆，
   正式版本應該到下面網站撈完整資料：
   https://taiwanstay.net.tw/

TODO:
- 用 requests + BeautifulSoup 抓列表
- 逐頁抓登記證號、名稱、地址、電話
- 用 geocoding 補經緯度
- 寫入 legal_lodging table
"""
import requests
from bs4 import BeautifulSoup


def fetch_taipei_legal_lodgings(limit: int = 100):
    """
    Skeleton: 抓台北市的合法旅宿。
    實際 endpoint 視官網結構決定，這裡只放架構。
    """
    # TODO: 實際的 search endpoint 與 payload
    # url = "https://taiwanstay.net.tw/Search"
    # resp = requests.post(url, data={"city": "台北市", "page": 1})
    # soup = BeautifulSoup(resp.text, "html.parser")
    # ...
    raise NotImplementedError("Hackathon demo uses init_db.py seed data instead")


if __name__ == "__main__":
    print("This is a skeleton. Run scrapers/init_db.py for demo data.")
