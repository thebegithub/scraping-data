import argparse
import csv
from pathlib import Path

csv.field_size_limit(2_147_483_647)

def load_usernames(path):
    if not Path(path).exists():
        return set()
    with Path(path).open("r", encoding="utf-8-sig", newline="") as src:
        return {
            (row.get("Username") or "").strip().lower()
            for row in csv.DictReader(src)
            if row.get("Username")
        }


def main():
    parser = argparse.ArgumentParser(description="Filter leads whose usernames already exist in another CSV.")
    parser.add_argument("--input", required=True)
    parser.add_argument("--exclude", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    excluded = load_usernames(args.exclude)
    with Path(args.input).open("r", encoding="utf-8-sig", newline="") as src:
        reader = csv.DictReader(src)
        fieldnames = reader.fieldnames or []
        rows = [
            row for row in reader
            if (row.get("Username") or "").strip().lower() not in excluded
        ]

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as dst:
        writer = csv.DictWriter(dst, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Input rows: {len(rows) + len(excluded)}")
    print(f"Excluded usernames loaded: {len(excluded)}")
    print(f"New rows written: {len(rows)} -> {output_path}")


if __name__ == "__main__":
    main()
