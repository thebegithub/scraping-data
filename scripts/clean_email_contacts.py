import argparse
import csv
import re
from pathlib import Path


BAD_EMAILS = {
    "bitcoin@email.com",
    "game@gmail.com",
    "59@gmail.com",
}

EMAIL_RE = re.compile(r"^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$", re.I)


def is_clean_email(email):
    email = (email or "").strip().lower()
    if not EMAIL_RE.match(email):
        return False
    if email in BAD_EMAILS:
        return False
    if email.endswith(".coms"):
        return False
    local, domain = email.split("@", 1)
    if len(local) < 3:
        return False
    if domain in {"email.com", "gmail.coms", "gmeil.com"}:
        return False
    return True


def main():
    parser = argparse.ArgumentParser(description="Filter obvious invalid or placeholder email rows.")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--rejects-output", required=True)
    args = parser.parse_args()

    with Path(args.input).open("r", encoding="utf-8-sig", newline="") as src:
        reader = csv.DictReader(src)
        fieldnames = reader.fieldnames or []
        rows = list(reader)

    clean = [row for row in rows if is_clean_email(row.get("Email"))]
    rejects = [row for row in rows if not is_clean_email(row.get("Email"))]

    for output, out_rows in [(args.output, clean), (args.rejects_output, rejects)]:
        path = Path(output)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="") as dst:
            writer = csv.DictWriter(dst, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(out_rows)

    print(f"Clean emails: {len(clean)} -> {args.output}")
    print(f"Rejected emails: {len(rejects)} -> {args.rejects_output}")


if __name__ == "__main__":
    main()

