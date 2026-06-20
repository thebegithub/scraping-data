import argparse
import csv
import re
import time
from pathlib import Path
from urllib.parse import quote_plus

from playwright.sync_api import sync_playwright


HANDLE_RE = re.compile(r"tiktok\.com/@([A-Za-z0-9._-]+)")


def discover_for_query(page, query, scrolls):
    url = f"https://www.tiktok.com/search/user?q={quote_plus(query)}"
    page.goto(url, wait_until="domcontentloaded", timeout=45000)
    page.wait_for_timeout(5000)
    handles = set()

    for _ in range(scrolls):
        hrefs = page.evaluate(
            """() => Array.from(document.querySelectorAll('a[href]'))
                .map(a => a.href)
                .filter(Boolean)"""
        )
        for href in hrefs:
            match = HANDLE_RE.search(href)
            if match:
                handle = match.group(1).split("/")[0]
                if handle and handle.lower() not in {"tiktok"}:
                    handles.add(handle)
        page.mouse.wheel(0, 2000)
        page.wait_for_timeout(2500)

    return sorted(handles)


def main():
    parser = argparse.ArgumentParser(description="Discover TikTok profile handles from public TikTok search pages.")
    parser.add_argument("--queries", required=True, help="Text file with one query per line.")
    parser.add_argument("--output", required=True, help="Output CSV path.")
    parser.add_argument("--scrolls", type=int, default=4, help="Scroll rounds per query.")
    args = parser.parse_args()

    queries = [
        line.strip().lstrip("\ufeff")
        for line in Path(args.queries).read_text(encoding="utf-8").splitlines()
        if line.strip().lstrip("\ufeff") and not line.strip().lstrip("\ufeff").startswith("#")
    ]

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    rows = []
    seen = set()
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

        for query in queries:
            try:
                handles = discover_for_query(page, query, args.scrolls)
                print(f"{query}: {len(handles)} handle(s)")
                for handle in handles:
                    key = handle.lower()
                    if key in seen:
                        continue
                    seen.add(key)
                    rows.append({
                        "Username": handle,
                        "Platform": "tiktok",
                        "Profile_URL": f"https://www.tiktok.com/@{handle}",
                        "Source_Query": query,
                    })
            except Exception as exc:
                print(f"{query}: ERROR {exc}")
            time.sleep(3)

        browser.close()

    with output_path.open("w", encoding="utf-8", newline="") as dst:
        writer = csv.DictWriter(dst, fieldnames=["Username", "Platform", "Profile_URL", "Source_Query"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {len(rows)} unique profile(s) -> {output_path}")


if __name__ == "__main__":
    main()
