from datetime import datetime
import json
from pathlib import Path
import re
from bs4 import BeautifulSoup
import requests

# --- CONFIGURATION (Edit these before running) ---
NOTICE_URL = "https://www.imsnsit.org/imsnsit/notifications.php"  # Replace with your notice board URL
KEYWORDS = [
    # Add your headline keywords/phrases here (case-insensitive)
    "East Campus",
    "Scholarship",
    "CSDA",
    "PM Yashasvi"
]
SQUARES = ["🟨", "🟩", "🟦", "🟫", "🟪"]

BASE_DIR = Path(__file__).resolve().parent
STATE_FILE = BASE_DIR / "notice_state.json"
DESKTOP_FILE = Path.home() / "OneDrive" / "Desktop" / "important_notices.txt"

DATE_PATTERN = re.compile(r"\b(\d{2}-\d{2}-\d{4})\b")
DATE_FORMAT = "%d-%m-%Y"
# ------------------------------------------------


def load_last_checked() -> datetime | None:
    """Load the last checked date (stored as DD-MM-YYYY) from disk."""
    if not STATE_FILE.exists():
        return None
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        raw_date = data.get("last_checked_date")
        if not raw_date:
            return None
        return datetime.strptime(raw_date, DATE_FORMAT)
    except (json.JSONDecodeError, ValueError, OSError):
        return None


def save_last_checked(latest_date: datetime) -> None:
    """Persist the latest checked date in DD-MM-YYYY format."""
    payload = {
        "last_checked_date": latest_date.strftime(DATE_FORMAT),
        "last_run_timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    STATE_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def fetch_html(url: str) -> str:
    """Fetch HTML content from the notice webpage."""
    headers = {"User-Agent": "Mozilla/5.0 (compatible; NoticeWatcher/1.0)"}
    response = requests.get(url, headers=headers, timeout=20)
    response.raise_for_status()
    return response.text


def parse_notices(html: str) -> list[dict]:
    """
    Parse notice rows containing td.list-data-focus, ignoring plum_head headers
    and <hr> separator rows.
    """
    soup = BeautifulSoup(html, "html.parser")
    notices: list[dict] = []

    for focus_td in soup.select("tr td.list-data-focus"):
        row = focus_td.find_parent("tr")
        if not row:
            continue

        # Skip if this row is somehow a header or separator
        if "plum_head" in (row.get("class") or []) or row.find("hr"):
            continue

        # Look for DD-MM-YYYY in the preceding sibling <td> first, then fallback to the full <tr>
        prev_td = focus_td.find_previous_sibling("td")
        date_source = prev_td.get_text(" ", strip=True) if prev_td else ""
        match = DATE_PATTERN.search(date_source) or DATE_PATTERN.search(
            row.get_text(" ", strip=True)
        )
        if not match:
            continue

        date_str = match.group(1)
        try:
            notice_date = datetime.strptime(date_str, DATE_FORMAT)
        except ValueError:
            continue

        # Extract notice link and text
        link_tag = focus_td.find("a", href=True)
        link = link_tag["href"].strip() if link_tag else ""
        link_text = (
            " ".join(link_tag.get_text(" ", strip=True).split()) if link_tag else ""
        )

        # Extract "Published By: ..." if present inside <font> or <b>
        pub_tag = focus_td.find("b")
        published_by = (
            " ".join(pub_tag.get_text(" ", strip=True).split()) if pub_tag else ""
        )

        # Build a clean headline for keyword matching and display
        parts = [p for p in [link_text, published_by] if p]
        headline = " | ".join(parts).strip()
        if not headline:
            raw_cell = " ".join(focus_td.get_text(" ", strip=True).split())
            headline = raw_cell.replace(date_str, "", 1).strip(" -|:\u2013\u2014")

        if headline:
            notices.append(
                {
                    "date": notice_date,
                    "date_str": date_str,
                    "headline": headline,
                    "link": link,
                }
            )

    return notices


def matches_keywords(headline: str, keywords: list[str]) -> bool:
    """Return True if any configured keyword appears in the headline (case-insensitive)."""
    cleaned_keywords = [
        kw.strip().lower()
        for kw in keywords
        if kw.strip() and not kw.strip().startswith("PLACEHOLDER_")
    ]
    if not cleaned_keywords:
        return False

    haystack = headline.lower()
    return any(kw in haystack for kw in cleaned_keywords)


def highlight_headline(headline: str, keywords: list[str]) -> str:
    """Wrap matched keywords in the headline with square emojis from SQUARES."""
    highlighted = headline
    for idx, kw in enumerate(keywords):
        cleaned = kw.strip()
        if not cleaned or cleaned.startswith("PLACEHOLDER_"):
            continue
        sq = SQUARES[idx]
        pattern = re.compile(re.escape(cleaned), re.IGNORECASE)
        highlighted = pattern.sub(
            lambda m, s=sq: f"{s}{m.group(0)}{s}", highlighted
        )
    return highlighted


def write_desktop_digest(matched_notices: list[dict]) -> None:
    """Write matching notices to Desktop/important_notices.txt."""
    DESKTOP_FILE.parent.mkdir(parents=True, exist_ok=True)
    run_stamp = datetime.now().strftime("%d-%m-%Y %H:%M")

    lines = [f"=== Checked: {run_stamp} ==="]
    for item in matched_notices:
        display_headline = highlight_headline(item["headline"], KEYWORDS)
        line = f"[{item['date_str']}] {display_headline}"
        print(item["headline"])
        # if item["link"]:
        #     line += f" -> {item['link']}"
        lines.append(line + "\n")
    lines.append("")

    with DESKTOP_FILE.open("w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main() -> None:
    last_checked = load_last_checked()
    html = fetch_html(NOTICE_URL)
    all_notices = parse_notices(html)

    if not all_notices:
        print("No notices parsed. Check NOTICE_URL or HTML structure.")
        return

    if last_checked is not None:
        fresh_notices = [n for n in all_notices if n["date"] >= last_checked]
    else:
        fresh_notices = all_notices

    matched = [n for n in fresh_notices if matches_keywords(n["headline"], KEYWORDS)]

    if matched:
        write_desktop_digest(matched)
        print(f"Found {len(matched)} matching notice(s). Updated {DESKTOP_FILE}")
    else:
        print("No new matching notices. Desktop untouched.")

    newest_date = max(n["date"] for n in all_notices)
    save_last_checked(newest_date)


if __name__ == "__main__":
    main()