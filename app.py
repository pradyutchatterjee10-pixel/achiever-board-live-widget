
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
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
    )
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
    "terms and conditions", "facebook", "twitter"
]

DATE_PATTERN = re.compile(
    r"\b\d{1,2}[-/ ](?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[-/ ,]*\d{2,4}\b"
    r"|\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
    re.IGNORECASE
)


def extract_date(text):
    match = DATE_PATTERN.search(text or "")
    return match.group(0) if match else "See official notice"


def fetch_board(board, url, limit=10):
    try:
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=25
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        items = []
        seen = set()

        for a in soup.select("a[href]"):
            title = " ".join(a.get_text(" ", strip=True).split())
            href = a.get("href", "").strip()

            if not href or href.startswith("#"):
                continue

            if href.lower().startswith(("javascript:", "mailto:", "tel:")):
                continue

            if not title or len(title) < 8:
                continue

            title_low = title.lower()

            if any(word in title_low for word in EXCLUDE):
                continue

            parent = a.parent
            parent_text = ""

            if parent:
                parent_text = " ".join(
                    parent.get_text(" ", strip=True).split()
                )

            combined_text = (title + " " + parent_text).lower()

            href_lower = href.lower()

            relevant = (
                any(word in combined_text for word in KEYWORDS)
                or "notice" in href_lower
                or "notification" in href_lower
                or "circular" in href_lower
                or "readwritedata" in href_lower
            )

            if not relevant:
                continue

            full_url = urljoin(url, href)

            if full_url in seen:
                continue

            if not full_url.startswith("https://"):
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

        return items

    except requests.RequestException as error:
        print(f"{board} request error: {error}")
        return []

    except Exception as error:
        print(f"{board} parsing error: {error}")
        return []


@lru_cache(maxsize=1)
def get_notice_data_cached(cache_key):
    data = []

    for board, source in SOURCES.items():
        notices = fetch_board(board, source)
        data.extend(notices)

    return {
        "updated": datetime.now(timezone.utc).isoformat(),
        "notices": data
    }


@app.get("/")
def index():
    return render_template(
        "index.html",
        official=OFFICIAL
    )


@app.get("/api/notices")
def api_notices():
    slot = int(
        datetime.now(timezone.utc).timestamp() // 1800
    )

    payload = get_notice_data_cached(slot)
    return jsonify(payload)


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
