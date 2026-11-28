
from datetime import datetime, timezone
from functools import lru_cache
from urllib.parse import urljoin
import re

import requests
from bs4 import BeautifulSoup
from flask import Flask, jsonify, render_template

app = Flask(__name__)

SOURCES = {
    "WBBSE": "https://wbbse.wb.gov.in/Web/Home",
    "WBCHSE": "https://wbchse.wb.gov.in/notices/",
}

OFFICIAL = {
    "WBBSE": "https://wbbse.wb.gov.in/",
    "WBCHSE": "https://wbchse.wb.gov.in/",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
}

KEYWORDS = [
    "notice", "notification", "circular", "routine",
    "examination", "exam", "result", "registration",
    "semester", "madhyamik", "higher secondary",
    "admit", "enrol", "enrollment", "academic",
    "holiday", "question", "scholarship", "syllabus",
    "revised", "corrigendum", "candidate", "school",
    "pariksha", "2026", "2027"
]

EXCLUDE = [
    "home", "about us", "contact us", "login",
    "read more", "view all", "privacy policy",
    "terms and conditions"
]

DATE_PATTERN = re.compile(
    r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b"
)


def extract_date(text):
    match = DATE_PATTERN.search(text or "")
    return match.group(0) if match else "See official notice"


def fetch_board(board, url, limit=10):
    try:
        # Short timeout prevents Gunicorn worker timeout.
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=(3, 5)
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        items = []
        seen = set()

        for a in soup.select("a[href]"):
            title = " ".join(a.get_text(" ", strip=True).split())
            href = a.get("href", "").strip()

            if not title or len(title) < 8 or not href:
                continue

            if href.startswith("#") or href.lower().startswith(
                ("javascript:", "mailto:", "tel:")
            ):
                continue

            title_low = title.lower()

            if any(word in title_low for word in EXCLUDE):
                continue

            parent_text = ""
            if a.parent:
                parent_text = " ".join(
                    a.parent.get_text(" ", strip=True).split()
                )

            combined = (title + " " + parent_text).lower()
            href_low = href.lower()

            relevant = (
                any(word in combined for word in KEYWORDS)
                or "notice" in href_low
                or "notification" in href_low
                or "circular" in href_low
                or "readwritedata" in href_low
            )

            if not relevant:
                continue

            full_url = urljoin(url, href)

            if not full_url.startswith("https://"):
                continue

            if full_url in seen:
                continue

            seen.add(full_url)

            items.append({
                "board": board,
                "title": title[:250],
                "url": full_url,
                "date": extract_date(parent_text)
            })

            if len(items) >= limit:
                break

        return items, "success"

    except requests.exceptions.Timeout as error:
        print(f"{board} connection timed out: {error}")
        return [], "timeout"

    except requests.exceptions.RequestException as error:
        print(f"{board} request failed: {error}")
        return [], "unavailable"

    except Exception as error:
        print(f"{board} parsing failed: {error}")
        return [], "error"


@lru_cache(maxsize=1)
def get_notice_data_cached(cache_key):
    data = []
    source_status = {}

    for board, source in SOURCES.items():
        notices, status = fetch_board(board, source)
        data.extend(notices)
        source_status[board] = status

    return {
        "updated": datetime.now(timezone.utc).isoformat(),
        "notices": data,
        "source_status": source_status
    }


@app.get("/")
def index():
    return render_template("index.html", official=OFFICIAL)


@app.get("/api/notices")
def api_notices():
    slot = int(datetime.now(timezone.utc).timestamp() // 1800)

    try:
        payload = get_notice_data_cached(slot)
        return jsonify(payload), 200

    except Exception as error:
        app.logger.exception("Notice API error: %s", error)

        return jsonify({
            "updated": datetime.now(timezone.utc).isoformat(),
            "notices": [],
            "source_status": {
                "WBBSE": "unavailable",
                "WBCHSE": "unavailable"
            }
        }), 200


@app.get("/health")
def health():
    return jsonify({
        "status": "ok",
        "app": "Achiever Tutorial Board Updates"
    })


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )
