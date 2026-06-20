import argparse
import csv
from pathlib import Path

csv.field_size_limit(2_147_483_647)

FIELDS = ["Username", "Platform", "Profile_URL", "Source_Query"]


def main():
    parser = argparse.ArgumentParser(description="Merge discovered TikTok profile CSV files.")
    parser.add_argument("--input-glob", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    rows = {}
    paths = sorted(Path().glob(args.input_glob))
    for path in paths:
        with path.open("r", encoding="utf-8-sig", newline="") as src:
            reader = csv.DictReader(src)
            for row in reader:
                username = (row.get("Username") or "").strip().lstrip("@")
                if not username:
                    continue
                key = username.lower()
                if key not in rows:
                    rows[key] = {
                        "Username": username,
                        "Platform": row.get("Platform") or "tiktok",
                        "Profile_URL": row.get("Profile_URL") or f"https://www.tiktok.com/@{username}",
                        "Source_Query": row.get("Source_Query") or "",
                    }
                else:
                    query = row.get("Source_Query") or ""
                    existing = rows[key].get("Source_Query") or ""
                    if query and query not in existing.split(" | "):
                        rows[key]["Source_Query"] = f"{existing} | {query}" if existing else query

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as dst:
        writer = csv.DictWriter(dst, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows.values())

    print(f"Merged {len(paths)} file(s).")
    print(f"Unique profiles: {len(rows)} -> {output_path}")


if __name__ == "__main__":
    main()
