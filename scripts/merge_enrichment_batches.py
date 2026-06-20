import argparse
import csv
from pathlib import Path


def merge_row(base, incoming):
    for key, value in incoming.items():
        if value and not base.get(key):
            base[key] = value
    return base


def main():
    parser = argparse.ArgumentParser(description="Merge enrichment batch CSV files into one complete CSV and one contacts-only CSV.")
    parser.add_argument("--input-glob", required=True, action="append")
    parser.add_argument("--output", required=True)
    parser.add_argument("--contacts-output", required=True)
    args = parser.parse_args()

    paths = []
    for pattern in args.input_glob:
        paths.extend(Path().glob(pattern))
    paths = sorted(set(paths))
    if not paths:
        raise SystemExit(f"No files matched: {args.input_glob}")

    rows_by_username = {}
    fieldnames = []
    for path in paths:
        with path.open("r", encoding="utf-8-sig", newline="") as src:
            reader = csv.DictReader(src)
            for field in reader.fieldnames or []:
                if field not in fieldnames:
                    fieldnames.append(field)
            for row in reader:
                username = (row.get("Username") or "").lower()
                if not username:
                    continue
                rows_by_username[username] = merge_row(rows_by_username.get(username, {}), row)

    rows = list(rows_by_username.values())
    contacts = [row for row in rows if row.get("Email") or row.get("Phone_WhatsApp")]

    for output in [Path(args.output), Path(args.contacts_output)]:
        output.parent.mkdir(parents=True, exist_ok=True)

    with Path(args.output).open("w", encoding="utf-8", newline="") as dst:
        writer = csv.DictWriter(dst, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    with Path(args.contacts_output).open("w", encoding="utf-8", newline="") as dst:
        writer = csv.DictWriter(dst, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(contacts)

    print(f"Merged {len(paths)} batch file(s).")
    print(f"All leads: {len(rows)} -> {args.output}")
    print(f"Contacts found: {len(contacts)} -> {args.contacts_output}")


if __name__ == "__main__":
    main()
