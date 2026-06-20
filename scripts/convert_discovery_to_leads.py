import argparse
import csv
from pathlib import Path

csv.field_size_limit(2_147_483_647)

FIELDS = [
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


def main():
    parser = argparse.ArgumentParser(description="Convert discovered TikTok profile CSV into Retropick lead schema.")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with input_path.open("r", encoding="utf-8-sig", newline="") as src:
        rows = list(csv.DictReader(src))

    out_rows = []
    seen = set()
    for row in rows:
        username = (row.get("Username") or "").lstrip("@").strip()
        if not username or username.lower() in seen:
            continue
        seen.add(username.lower())
        out_rows.append({
            "Username": username,
            "Email": "",
            "Phone_WhatsApp": "",
            "Bio": "",
            "Platform_Source": "tiktok",
            "Profile_URL": row.get("Profile_URL") or f"https://www.tiktok.com/@{username}",
            "Post_URL": "",
            "Source_Topic": row.get("Source_Query") or "",
            "Relevance_Status": "unreviewed",
        })

    with output_path.open("w", encoding="utf-8", newline="") as dst:
        writer = csv.DictWriter(dst, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(out_rows)

    print(f"Wrote {len(out_rows)} lead row(s) -> {output_path}")


if __name__ == "__main__":
    main()
