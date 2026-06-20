import csv
import re
import time
import sys
import random
from pathlib import Path

try:
    import requests
except ImportError:
    print("pip install requests")
    sys.exit(1)

FAKE = {'u002f@', 'example.com', 'domain.com', 'test.com', 'test@gmail.com'}
EMAIL_RE = re.compile(r'^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$', re.I)
PHONE_RE = re.compile(r'(?:\+?\d{1,3}[-.\s]?)?\(?\d{2,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}')

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.5',
}

def is_valid_email(e):
    e = e.strip().lower()
    if not EMAIL_RE.match(e):
        return False
    if any(p in e for p in FAKE):
        return False
    local, domain = e.split('@', 1)
    return len(local) >= 3 and len(domain) >= 4

def scrape_tiktok_profile(username, session):
    """Scrape TikTok profile page for email"""
    try:
        url = f'https://www.tiktok.com/@{username}'
        resp = session.get(url, headers=HEADERS, timeout=15, allow_redirects=True)
        html = resp.text

        # Extract emails
        raw_emails = re.findall(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', html, re.I)
        valid_emails = [e.lower() for e in raw_emails if is_valid_email(e)]

        # Extract phones
        raw_phones = re.findall(PHONE_RE, html)
        phones = [p.strip() for p in raw_phones if len(p.replace(' ', '').replace('-', '').replace('+', '')) >= 8]

        # Extract bio from meta tags
        bio = ''
        bio_match = re.search(r'<meta\s+name="description"\s+content="([^"]+)"', html)
        if bio_match:
            bio = bio_match.group(1)[:200]

        return valid_emails[0] if valid_emails else '', phones[0] if phones else '', bio
    except Exception as ex:
        return '', '', ''

def main():
    existing_emails = set()
    existing_users = set()
    unified_path = 'all_emails_unified.csv'

    if Path(unified_path).exists():
        with open(unified_path) as f:
            for line in f:
                e = line.strip().lower()
                if e and '@' in e and is_valid_email(e):
                    existing_emails.add(e)
    print(f'Existing emails: {len(existing_emails)}')

    # Collect profiles
    all_profiles = set()
    for f in Path('outputs').glob('discovered_tiktok_profiles*.csv'):
        try:
            with open(f) as fh:
                reader = csv.DictReader(fh)
                for row in reader:
                    u = row.get('Username') or row.get('username') or ''
                    if u and len(u) > 2:
                        all_profiles.add(u.lower())
        except:
            pass

    profiles_to_check = [p for p in sorted(all_profiles) if p not in existing_users]
    print(f'Profiles to check: {len(profiles_to_check)}')
    print(f'Target: 3000 emails')

    session = requests.Session()
    output_path = 'outputs/tiktok_profile_scrape.csv'
    new_emails = 0
    empty_streak = 0

    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Username', 'Email', 'Phone', 'Bio', 'Source'])

        for i, username in enumerate(profiles_to_check):
            if len(existing_emails) + new_emails >= 3000:
                print(f'\nTarget reached: {len(existing_emails) + new_emails} emails!')
                break

            if empty_streak >= 30:
                print(f'\n  [30 empty - waiting 60s]')
                time.sleep(60)
                empty_streak = 0

            email, phone, bio = scrape_tiktok_profile(username, session)

            if email and email not in existing_emails:
                existing_emails.add(email)
                new_emails += 1
                empty_streak = 0
                status = f'FOUND: {email}'
            elif phone:
                status = f'PHONE: {phone}'
                empty_streak += 1
            else:
                status = '-'
                empty_streak += 1

            writer.writerow([username, email, phone, bio[:100] if bio else '', 'tiktok_profile'])
            f.flush()

            if (i + 1) % 10 == 0 or email:
                print(f'  {i+1}/{len(profiles_to_check)} @{username}: {status} [{len(existing_emails)+new_emails}/3000]', flush=True)

            time.sleep(random.uniform(1, 2.5))

    # Update unified file
    with open(unified_path, 'w') as f:
        for e in sorted(existing_emails):
            f.write(e + '\n')

    print(f'\n=== DONE ===')
    print(f'New emails: {new_emails}')
    print(f'Total: {len(existing_emails)}')

if __name__ == '__main__':
    main()
