import argparse
import csv
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Split contact CSV into email-only and phone-only files.")
    parser.add_argument("--input", required=True)
    parser.add_argument("--email-output", required=True)
    parser.add_argument("--phone-output", required=True)
    args = parser.parse_args()

    with Path(args.input).open("r", encoding="utf-8-sig", newline="") as src:
        reader = csv.DictReader(src)
        fieldnames = reader.fieldnames or []
        rows = list(reader)

    email_rows = [row for row in rows if row.get("Email")]
    phone_rows = [row for row in rows if row.get("Phone_WhatsApp") and not row.get("Email")]

    for path_text, out_rows in [(args.email_output, email_rows), (args.phone_output, phone_rows)]:
        path = Path(path_text)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="") as dst:
            writer = csv.DictWriter(dst, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(out_rows)

    print(f"Email rows: {len(email_rows)} -> {args.email_output}")
    print(f"Phone-only rows: {len(phone_rows)} -> {args.phone_output}")


if __name__ == "__main__":
    main()

