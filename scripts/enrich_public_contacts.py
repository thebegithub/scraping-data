import argparse
import csv
import re
import time
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright


EMAIL_RE = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
PHONE_RE = re.compile(r"(?<!\d)(?:\+?62|0)(?:[\s().-]?\d){8,14}(?!\d)")


def normalize_phone(value):
    if not value:
        return ""
    digits = re.sub(r"\D+", "", value)
    if not digits:
        return ""
    if digits.startswith("62"):
        return "+" + digits
    if digits.startswith("0"):
        return "+62" + digits[1:]
    if value.strip().startswith("+"):
        return "+" + digits
    return digits


def find_first(pattern, text):
    match = pattern.search(text or "")
    return match.group(0).strip() if match else ""


def clean_obfuscated_email(text):
    if not text:
        return text
    text = re.sub(r"\s+(?:at|\[at\]|\(at\))\s+", "@", text, flags=re.I)
    text = re.sub(r"\s+(?:dot|\[dot\]|\(dot\))\s+", ".", text, flags=re.I)
    return text


def is_external_url(url):
    if not url:
        return False
    host = urlparse(url).netloc.lower()
    if not host:
        return False
    blocked = ("tiktok.com", "byteoversea.com", "tiktokcdn", "ttwstatic")
    return not any(part in host for part in blocked)


def scrape_profile(page, profile_url):
    page.goto(profile_url, wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(3500)

    text = clean_obfuscated_email(page.locator("body").inner_text(timeout=5000))
    hrefs = page.evaluate(
        """() => Array.from(document.querySelectorAll('a[href]'))
            .map(a => a.href)
            .filter(Boolean)"""
    )
    external_links = []
    for href in hrefs:
        if href.startswith("mailto:"):
            external_links.append(href)
        elif is_external_url(href):
            external_links.append(href)

    email = find_first(EMAIL_RE, text + " " + " ".join(external_links))
    phone = normalize_phone(find_first(PHONE_RE, text))

    return {
        "Email": email.lower(),
        "Phone_WhatsApp": phone,
        "Profile_Public_Text": " ".join(text.split())[:1000],
        "External_Links": " | ".join(dict.fromkeys(external_links))[:2000],
    }


def main():
    parser = argparse.ArgumentParser(description="Enrich TikTok lead CSV with public contact details visible on profile pages.")
    parser.add_argument("--input", required=True, help="Input lead CSV.")
    parser.add_argument("--output", required=True, help="Output enriched CSV.")
    parser.add_argument("--delay", type=float, default=3.0, help="Delay between profiles.")
    parser.add_argument("--offset", type=int, default=0, help="Start row offset.")
    parser.add_argument("--limit", type=int, default=0, help="Maximum rows to process. 0 means all rows after offset.")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with input_path.open("r", encoding="utf-8-sig", newline="") as src:
        rows = list(csv.DictReader(src))

    selected_indexes = list(range(args.offset, len(rows)))
    if args.limit > 0:
        selected_indexes = selected_indexes[: args.limit]

    extra_fields = ["Profile_Public_Text", "External_Links"]
    fieldnames = list(rows[0].keys()) if rows else []
    for field in extra_fields:
        if field not in fieldnames:
            fieldnames.append(field)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1365, "height": 900},
            locale="en-US",
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/136.0.0.0 Safari/537.36"
            ),
        )
        page = context.new_page()

        for index in selected_indexes:
            row = rows[index]
            profile_url = row.get("Profile_URL") or ""
            if not profile_url:
                continue
            try:
                enriched = scrape_profile(page, profile_url)
                if not row.get("Email") and enriched.get("Email"):
                    row["Email"] = enriched["Email"]
                if not row.get("Phone_WhatsApp") and enriched.get("Phone_WhatsApp"):
                    row["Phone_WhatsApp"] = enriched["Phone_WhatsApp"]
                row["Profile_Public_Text"] = enriched["Profile_Public_Text"]
                row["External_Links"] = enriched["External_Links"]
                print(f"{index + 1}/{len(rows)} {row.get('Username')}: email={row.get('Email') or '-'} phone={row.get('Phone_WhatsApp') or '-'}", flush=True)
            except Exception as exc:
                row["Profile_Public_Text"] = f"ENRICH_ERROR: {exc}"
                print(f"{index + 1}/{len(rows)} {row.get('Username')}: ERROR {exc}", flush=True)
            time.sleep(args.delay)

        browser.close()

    with output_path.open("w", encoding="utf-8", newline="") as dst:
        writer = csv.DictWriter(dst, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote enriched CSV -> {output_path}")


if __name__ == "__main__":
    main()
