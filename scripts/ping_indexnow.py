# -*- coding: utf-8 -*-
"""
IndexNow 自動推送腳本：將全站最新網址一鍵提交至 api.indexnow.org
同步通知 Microsoft Bing（ChatGPT Search 核心索引源）、Yandex、Naver 等搜尋引擎立即抓取全站內頁
"""
import json
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlparse

ROOT_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT_DIR / "config.json"
SITEMAP_PATH = ROOT_DIR / "dist" / "sitemap.xml"
DEFAULT_KEY = "c8f92a4e71b34d509e1a6b8c2d4f7e3a"


def push_indexnow():
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    base_url = config["base_url"].rstrip("/")
    key = config.get("indexnow_key", DEFAULT_KEY)

    tree = ET.parse(SITEMAP_PATH)
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    urls = [el.text.strip() for el in tree.findall(".//sm:loc", ns) if el.text]

    parsed = urlparse(base_url)
    payload = {
        "host": parsed.netloc,
        "key": key,
        "keyLocation": f"{base_url}/{key}.txt",
        "urlList": urls,
    }

    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        "https://api.indexnow.org/indexnow",
        data=data,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            print(f"[SUCCESS] IndexNow 提交成功！HTTP {resp.status}，已將全站 {len(urls)} 個網址推播給 Bing 與 AI 搜尋索引網路。")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")
        print(f"[WARN] IndexNow 回應 HTTP {e.code}: {body}")


if __name__ == "__main__":
    push_indexnow()
