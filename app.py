from datetime import datetime, timezone
from functools import lru_cache
import re
import requests
from bs4 import BeautifulSoup
from flask import Flask, jsonify, render_template

app = Flask(__name__)

SOURCES = {
    "WBBSE": "https://wbbse.wb.gov.in/Web/Home",
    "WBCHSE": "https://wbchse.wb.gov.in/home/",
}
OFFICIAL = {
    "WBBSE": "https://wbbse.wb.gov.in/",
    "WBCHSE": "https://wbchse.wb.gov.in/",
}
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; AchieverTutorialBoardWidget/1.0)"}

# Best-effort page parser. Official sites may change their markup; the official
# links remain available in the widget even if live extraction fails.
def fetch_board(board, url, limit=7):
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        items, seen = [], set()
        for a in soup.select("a[href]"):
            title = " ".join(a.get_text(" ", strip=True).split())
            href = a.get("href", "").strip()
            if not title or len(title) < 8 or not href:
                continue
            title_low = title.lower()
            # Exclude navigation and generic site links; keep notice-like titles.
            if any(x in title_low for x in ["home", "about us", "contact", "login", "read more", "view all"]):
                continue
            if not any(x in title_low for x in ["notice", "notification", "routine", "exam", "result", "registration", "semester", "madhyamik", "higher secondary", "circular", "syllabus", "admit", "enrol", "enrollment", "academic", "holiday", "question", "scholarship", "update"]):
                continue
            if href.startswith("#") or href.lower().startswith("javascript:"):
                continue
            if href.startswith("/"):
                from urllib.parse import urljoin
                href = urljoin(url, href)
            elif not href.startswith("http"):
                from urllib.parse import urljoin
                href = urljoin(url, href)
            if href in seen:
                continue
            seen.add(href)
            items.append({"board": board, "title": title[:220], "url": href, "date": "See official notice"})
            if len(items) >= limit:
                break
        return items
    except Exception:
        return []

@lru_cache(maxsize=1)
def get_notice_data_cached(cache_key):
    data = []
    for board, source in SOURCES.items():
        notices = fetch_board(board, source)
        data.extend(notices)
    return {"updated": datetime.now(timezone.utc).isoformat(), "notices": data}

@app.get("/")
def index():
    return render_template("index.html", official=OFFICIAL)

@app.get("/api/notices")
def api_notices():
    # 30-minute cache; cache key changes every half hour.
    slot = int(datetime.now(timezone.utc).timestamp() // 1800)
    payload = get_notice_data_cached(slot)
    return jsonify(payload)

@app.get("/health")
def health():
    return jsonify({"status": "ok", "app": "Achiever Tutorial Board Updates"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
