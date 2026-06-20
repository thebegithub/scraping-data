import argparse
import csv
import re
from pathlib import Path


OUTPUT_FIELDS = [
    "Username",
    "Email",
    "Phone_WhatsApp",
    "Bio",
    "Platform_Source",
    "Profile_URL",
    "Post_URL",
    "Source_Topic",
    "Relevance_Status",
]

EMAIL_RE = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
PHONE_RE = re.compile(r"(?<!\d)(?:\+?62|0)(?:[\s.-]?\d){8,14}(?!\d)")


def first_value(row, names):
    lower = {k.lower().strip(): v for k, v in row.items() if k}
    for name in names:
        value = lower.get(name.lower())
        if value:
            return value.strip()
    return ""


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


def extract_first(pattern, text):
    if not text:
        return ""
    match = pattern.search(text)
    return match.group(0).strip() if match else ""


def normalize_row(row):
    username = first_value(row, ["username", "user", "author", "account", "handle", "account_name"])
    platform = first_value(row, ["platform", "source_platform"]) or "tiktok"
    caption = first_value(row, ["caption", "description", "text", "title", "bio", "bio_text"])
    hashtags = first_value(row, ["hashtags", "tags", "source_hashtag", "keyword", "topic", "category"])
    profile_url = first_value(row, ["profile_url", "author_url", "account_url"])
    post_url = first_value(row, ["post_url", "video_url", "url", "permalink"])

    url_handle = re.search(r"tiktok\.com/@([^/?#]+)", post_url)
    if url_handle:
        username = url_handle.group(1)
    if username and not profile_url:
        profile_url = f"https://www.tiktok.com/@{username.lstrip('@')}"

    combined_text = " ".join(part for part in [caption, hashtags] if part)
    email = first_value(row, ["email", "public_email", "mail"]) or extract_first(EMAIL_RE, combined_text)
    phone = first_value(row, ["phone", "whatsapp", "phone_whatsapp", "public_phone"])
    phone = normalize_phone(phone or extract_first(PHONE_RE, combined_text))

    return {
        "Username": username.lstrip("@"),
        "Email": email.lower(),
        "Phone_WhatsApp": phone,
        "Bio": caption,
        "Platform_Source": platform.lower(),
        "Profile_URL": profile_url,
        "Post_URL": post_url,
        "Source_Topic": hashtags,
        "Relevance_Status": "unreviewed",
    }


def main():
    parser = argparse.ArgumentParser(description="Normalize Alberto scraper CSV export into Retropick lead schema.")
    parser.add_argument("--input", required=True, help="Path to scraper CSV export.")
    parser.add_argument("--output", required=True, help="Path for normalized CSV.")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with input_path.open("r", encoding="utf-8-sig", newline="") as src:
        reader = csv.DictReader(src)
        rows = [normalize_row(row) for row in reader]

    with output_path.open("w", encoding="utf-8", newline="") as dst:
        writer = csv.DictWriter(dst, fieldnames=OUTPUT_FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Normalized {len(rows)} rows -> {output_path}")


if __name__ == "__main__":
    main()
