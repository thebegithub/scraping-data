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

ALIASES = {
    "Username": ["username", "user", "handle", "account", "account_name", "author", "tiktok_id"],
    "Email": ["email", "public_email", "mail", "e-mail"],
    "Phone_WhatsApp": ["phone", "whatsapp", "phone_whatsapp", "public_phone", "mobile"],
    "Bio": ["bio", "bio_text", "caption", "description", "text", "profile_text"],
    "Platform_Source": ["platform", "platform_source", "source", "source_platform"],
    "Profile_URL": ["profile_url", "author_url", "account_url"],
    "Post_URL": ["post_url", "video_url", "url", "permalink"],
    "Source_Topic": ["source_topic", "source_hashtag", "hashtag", "hashtags", "keyword", "topic"],
    "Relevance_Status": ["relevance_status", "status", "review_status"],
}

EMAIL_RE = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
PHONE_RE = re.compile(r"(?<!\d)(?:\+?62|0)(?:[\s.-]?\d){8,14}(?!\d)")


def get_value(row, aliases):
    normalized = {k.lower().strip(): (v or "").strip() for k, v in row.items() if k}
    for alias in aliases:
        value = normalized.get(alias.lower())
        if value:
            return value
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


def extract(pattern, text):
    match = pattern.search(text or "")
    return match.group(0).strip() if match else ""


def normalize_row(row, fallback_source):
    out = {}
    for field, aliases in ALIASES.items():
        out[field] = get_value(row, aliases)

    text_blob = " ".join([out.get("Bio", ""), out.get("Source_Topic", "")])
    if not out["Email"]:
        out["Email"] = extract(EMAIL_RE, text_blob)
    if not out["Phone_WhatsApp"]:
        out["Phone_WhatsApp"] = extract(PHONE_RE, text_blob)

    out["Username"] = out["Username"].lstrip("@").strip()
    out["Email"] = out["Email"].lower().strip()
    out["Phone_WhatsApp"] = normalize_phone(out["Phone_WhatsApp"])
    out["Platform_Source"] = (out["Platform_Source"] or fallback_source).lower()
    out["Relevance_Status"] = out["Relevance_Status"] or "unreviewed"
    return out


def dedupe_key(row):
    if row["Email"]:
        return ("email", row["Email"])
    if row["Username"]:
        return ("username", row["Platform_Source"], row["Username"].lower())
    if row["Profile_URL"]:
        return ("profile", row["Profile_URL"].lower())
    return ("row", "|".join(row.get(field, "") for field in OUTPUT_FIELDS))


def merge_rows(existing, incoming):
    merged = dict(existing)
    for field in OUTPUT_FIELDS:
        if not merged.get(field) and incoming.get(field):
            merged[field] = incoming[field]
    return merged


def main():
    parser = argparse.ArgumentParser(description="Merge local Retropick raw lead CSVs into one master CSV.")
    parser.add_argument("--input-dir", default="raw_leads", help="Folder containing raw CSV files.")
    parser.add_argument("--output", default="outputs/master_leads.csv", help="Output master CSV path.")
    args = parser.parse_args()

    input_dir = Path(args.input_dir)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    merged = {}
    csv_files = sorted(path for path in input_dir.glob("*.csv") if path.resolve() != output_path.resolve())

    for csv_path in csv_files:
        fallback_source = csv_path.stem
        with csv_path.open("r", encoding="utf-8-sig", newline="") as src:
            reader = csv.DictReader(src)
            for raw_row in reader:
                row = normalize_row(raw_row, fallback_source)
                key = dedupe_key(row)
                merged[key] = merge_rows(merged[key], row) if key in merged else row

    rows = list(merged.values())
    rows.sort(key=lambda row: (row["Platform_Source"], row["Username"], row["Email"]))

    with output_path.open("w", encoding="utf-8", newline="") as dst:
        writer = csv.DictWriter(dst, fieldnames=OUTPUT_FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Scanned {len(csv_files)} CSV file(s).")
    print(f"Wrote {len(rows)} unique lead row(s) -> {output_path}")


if __name__ == "__main__":
    main()

