import argparse
import csv
import random
import re
import sys
import time
from pathlib import Path

csv.field_size_limit(10**7)

from playwright.sync_api import sync_playwright


FAKE_PATTERNS = {'u002f@', 'example.com', 'domain.com', 'test.com'}
EMAIL_RE = re.compile(r'^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$', re.I)

USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:136.0) Gecko/20100101 Firefox/136.0',
]


def is_valid_email(email):
    e = email.strip().lower()
    if not EMAIL_RE.match(e):
        return False
    if any(p in e for p in FAKE_PATTERNS):
        return False
    local, domain = e.split('@', 1)
    if len(local) < 3 or len(domain) < 4:
        return False
    return True


def scrape_profile(page, username):
    try:
        url = f'https://www.tiktok.com/@{username}'
        resp = page.goto(url, wait_until='domcontentloaded', timeout=20000)
        page.wait_for_timeout(3500)
        html = page.content()
        text = ''
        try:
            text = page.locator('body').inner_text(timeout=3000)
        except:
            pass

        raw = re.findall(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', html + ' ' + text, re.I)
        valid = list(set(e.lower() for e in raw if is_valid_email(e)))

        bio = ' '.join(text.split())[:300] if text else ''

        ext_links = re.findall(r'href="(https?://[^"]+)"', html)
        external = [l for l in ext_links if not any(b in l for b in
                    ('tiktok.com', 'tiktokcdn', 'byteoversea', 'google', 'gstatic', 'facebook', 'apple'))]

        return {
            'email': valid[0] if valid else '',
            'all_emails': valid,
            'bio': bio,
            'external_links': external[:5],
        }
    except:
        return {'email': '', 'all_emails': [], 'bio': '', 'external_links': []}


def load_profiles_from_csv(filepath):
    profiles = set()
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            u = row.get('Username', '').strip()
            if u and len(u) > 2:
                profiles.add(u)
    return sorted(profiles)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile-dir", required=True, help="Directory with profile CSV files")
    parser.add_argument("--output", required=True)
    parser.add_argument("--target", type=int, default=500)
    parser.add_argument("--existing", type=str, default="")
    parser.add_argument("--max-profiles", type=int, default=3000)
    args = parser.parse_args()

    existing_emails = set()
    existing_users = set()
    if args.existing and Path(args.existing).exists():
        with open(args.existing, 'r', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                e = row.get('Email', '').strip().lower()
                u = row.get('Username', '').strip().lower()
                if e and is_valid_email(e):
                    existing_emails.add(e)
                if u:
                    existing_users.add(u)
        print(f'Existing: {len(existing_emails)} emails, {len(existing_users)} users')

    all_profiles = set()
    profile_dir = Path(args.profile_dir)
    for csv_file in profile_dir.glob('*.csv'):
        if csv_file.name.startswith('discovered_tiktok_profiles'):
            profiles = load_profiles_from_csv(csv_file)
            new = [p for p in profiles if p.lower() not in existing_users]
            all_profiles.update(new)
            print(f'  {csv_file.name}: {len(new)} new profiles')

    profiles_list = sorted(all_profiles)[:args.max_profiles]
    print(f'\nTotal unique new profiles to check: {len(profiles_list)}')

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ['Username', 'Email', 'Phone_WhatsApp', 'Bio', 'Platform_Source',
                   'Profile_URL', 'Post_URL', 'Source_Topic', 'Relevance_Status',
                   'External_Links', 'All_Emails']

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=True,
            args=['--disable-blink-features=AutomationControlled', '--no-sandbox']
        )

        emails_found = len(existing_emails)
        consecutive_empty = 0
        context = None
        page = None

        def new_context():
            nonlocal context, page
            if context:
                try:
                    context.close()
                except:
                    pass
            ua = random.choice(USER_AGENTS)
            context = browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                locale='en-US',
                user_agent=ua,
            )
            page = context.new_page()
            page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

        new_context()

        mode = 'a' if existing_users else 'w'
        with output_path.open(mode, newline='', encoding='utf-8') as dst:
            writer = csv.DictWriter(dst, fieldnames=fieldnames)
            if not existing_users:
                writer.writeheader()

            print(f'\n=== Extracting emails (target: {args.target}, current: {emails_found}) ===')
            for i, username in enumerate(profiles_list):
                if emails_found >= args.target:
                    print(f'\nTarget reached: {emails_found} emails!')
                    break

                if consecutive_empty >= 25:
                    print(f'\n  [25 empty, pausing 60s + rotating context]')
                    time.sleep(60)
                    consecutive_empty = 0
                    new_context()

                result = scrape_profile(page, username)
                email = result['email']

                if email:
                    emails_found += 1
                    consecutive_empty = 0
                else:
                    consecutive_empty += 1

                writer.writerow({
                    'Username': username,
                    'Email': email,
                    'Phone_WhatsApp': '',
                    'Bio': result['bio'][:300],
                    'Platform_Source': 'tiktok',
                    'Profile_URL': f'https://www.tiktok.com/@{username}',
                    'Post_URL': '',
                    'Source_Topic': 'existing_profiles',
                    'Relevance_Status': 'unreviewed',
                    'External_Links': ' | '.join(result['external_links']),
                    'All_Emails': ' | '.join(result['all_emails']),
                })
                dst.flush()

                m = f'e={email}' if email else '-'
                print(f'  {i+1}/{len(profiles_list)} @{username}: {m} [{emails_found}/{args.target}]', flush=True)
                time.sleep(random.uniform(1.5, 3.0))

        print(f'\n=== Done ===')
        print(f'Total emails: {emails_found}')
        print(f'Output: {output_path}')
        browser.close()


if __name__ == '__main__':
    main()
