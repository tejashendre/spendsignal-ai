"""Fetches headlines per spend category from Google News RSS into SQLite."""
import os
import re
import sqlite3
import sys
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse

import requests

DB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
DB_PATH = os.path.join(DB_DIR, "spendsignal.db")

# Per category: what to search for, and the words a headline must contain to count.
# Google News matches loosely, so the second part keeps unrelated stories out.
SPEND_CATEGORIES = {
    "Logistics": (
        '"freight rates" OR "shipping costs" OR "container rates" OR "port delays" OR "shipping disruption"',
        r"freight|shipping|container|port\b|ports\b|cargo|tanker|supply chain|logistic",
    ),
    "Cloud Software": (
        '"cloud prices" OR "cloud costs" OR "SaaS prices" OR "software prices" OR "subscription price increase"',
        r"cloud|saas|software|subscription|aws|azure|licen[cs]",
    ),
    "Energy": (
        '"energy prices" OR "electricity prices" OR "gas prices" OR "power prices"',
        r"energy|electric|power|gas\b|utility|utilities|oil\b",
    ),
    "Travel": (
        '"airfares" OR "air fares" OR "airline strike" OR "hotel rates" OR "business travel costs"',
        r"air ?fare|airline|flight|hotel|travel|airport",
    ),
    "Office Supplies": (
        '"paper prices" OR "pulp prices" OR "office supplies" prices OR "packaging prices"',
        r"paper|pulp|office suppl|stationery|packaging",
    ),
    "Professional Services": (
        '"legal fees" OR "law firm rates" OR "consulting fees" OR "billing rates" OR "audit fees"',
        r"legal|law firm|lawyer|consult|audit|billing",
    ),
    "Marketing Spend": (
        '"ad prices" OR "ad rates" OR "advertising costs" OR "ad spend" OR "CPM"',
        r"\bads?\b|advertis|marketing|cpm",
    ),
    "Hardware": (
        '"memory prices" OR "DRAM prices" OR "chip shortage" OR "PC prices" OR "server prices"',
        r"memory|dram|nand|chip|semiconductor|\bpcs?\b|laptop|server|hardware",
    ),
}

TIMESPANS = ("24h", "7d", "30d")
HEADERS = {"User-Agent": "spendsignal-ai (+https://github.com/tejashendre/spendsignal-ai)"}


def connect():
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS headlines (
            category TEXT NOT NULL, title TEXT NOT NULL, url TEXT NOT NULL,
            publisher TEXT, published TEXT, direction TEXT,
            PRIMARY KEY (category, url)
        );
        CREATE TABLE IF NOT EXISTS scores (
            category TEXT PRIMARY KEY, score INTEGER, rising INTEGER, falling INTEGER, total INTEGER
        );
        CREATE TABLE IF NOT EXISTS runs (
            id INTEGER PRIMARY KEY, timespan TEXT, finished_at TEXT, failed TEXT, brief TEXT, brief_source TEXT
        );
        """
    )
    return conn


def parse_feed(xml, category):
    """Turns one RSS answer into rows, dropping repeats and headlines off the topic."""
    keep = re.compile(SPEND_CATEGORIES[category][1], re.IGNORECASE)
    rows, seen = [], set()
    for item in ET.fromstring(xml).iter("item"):
        source = item.find("source")
        publisher = (source.text or "").strip() if source is not None else ""
        title = (item.findtext("title") or "").strip()
        if publisher and title.endswith(" - " + publisher):
            title = title[: -len(publisher) - 3].strip()
        url = (item.findtext("link") or "").strip()
        key = re.sub(r"\W+", " ", title).lower().strip()
        # A web address is the only thing the dashboard will offer as a link.
        if not key or key in seen or urlparse(url).scheme != "https" or not keep.search(title):
            continue
        seen.add(key)
        try:
            published = parsedate_to_datetime(item.findtext("pubDate")).astimezone(timezone.utc).isoformat()
        except (TypeError, ValueError):
            published = None
        rows.append({"title": title, "url": url, "publisher": publisher, "published": published})
    return rows


def fetch_category(category, timespan):
    """Returns the headlines, or None when the source could not be read."""
    query = f"({SPEND_CATEGORIES[category][0]}) when:{timespan}"
    try:
        response = requests.get(
            "https://news.google.com/rss/search",
            params={"q": query, "hl": "en-US", "gl": "US", "ceid": "US:en"},
            headers=HEADERS,
            timeout=15,
        )
        response.raise_for_status()
        return parse_feed(response.content, category)
    except (requests.RequestException, ET.ParseError) as error:
        print(f"[WARNING] {category}: {error}")
        return None


def sync_data(timespan="7d"):
    """Replaces each category's headlines. A category that fails is emptied and
    named, so old headlines are never shown as if they were from this run."""
    if timespan not in TIMESPANS:
        raise ValueError(f"timespan must be one of {', '.join(TIMESPANS)}")
    with ThreadPoolExecutor(4) as pool:
        fetched = dict(zip(SPEND_CATEGORIES, pool.map(lambda c: fetch_category(c, timespan), SPEND_CATEGORIES)))
    failed = [category for category, rows in fetched.items() if rows is None]
    if len(failed) == len(fetched):
        raise ConnectionError("Google News could not be reached. The last results are unchanged.")

    conn = connect()
    with conn:
        conn.execute("DELETE FROM headlines")
        for category, rows in fetched.items():
            conn.executemany(
                "INSERT OR IGNORE INTO headlines (category, title, url, publisher, published)"
                " VALUES (:category, :title, :url, :publisher, :published)",
                [{**row, "category": category} for row in rows or []],
            )
        conn.execute(
            "INSERT INTO runs (timespan, finished_at, failed) VALUES (?, datetime('now'), ?)",
            (timespan, ", ".join(failed)),
        )
    conn.close()
    return {category: len(rows or []) for category, rows in fetched.items()}


if __name__ == "__main__":
    for name, count in sync_data(sys.argv[1] if len(sys.argv) > 1 else "7d").items():
        print(f"{name}: {count} headlines")
