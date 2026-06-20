import argparse
import csv
import random
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright


FAKE_EMAILS = {
    'example@example.com', 'email@example.com', 'test@test.com',
    'your@email.com', 'name@domain.com', 'user@example.com',
}
EMAIL_RE = re.compile(r'^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$', re.I)

USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:136.0) Gecko/20100101 Firefox/136.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.3 Safari/605.1.15',
]


def is_valid_email(email):
    email = email.strip().lower()
    if not EMAIL_RE.match(email):
        return False
    if email in FAKE_EMAILS or 'example.com' in email or 'domain.com' in email:
        return False
    local, domain = email.split('@', 1)
    if len(local) < 3 or len(domain) < 4:
        return False
    return True


def scrape_profile(page, username):
    try:
        url = f'https://www.tiktok.com/@{username}'
        resp = page.goto(url, wait_until='domcontentloaded', timeout=25000)
        page.wait_for_timeout(4000)
        html = page.content()
        text = ''
        try:
            text = page.locator('body').inner_text(timeout=3000)
        except:
            pass

        raw = re.findall(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', html + ' ' + text, re.I)
        valid = list(set(e.lower() for e in raw if is_valid_email(e)))
        bio = ' '.join(text.split())[:400] if text else ''
        return valid[0] if valid else '', bio
    except:
        return '', ''


def google_search(page, query, max_pages=3):
    profiles = set()
    for pg in range(max_pages):
        try:
            url = f'https://www.google.com/search?q={query.replace(" ", "+")}&start={pg*10}&num=10'
            page.goto(url, wait_until='domcontentloaded', timeout=15000)
            page.wait_for_timeout(random.uniform(2000, 4000) / 1000)
            html = page.content()
            text = ''
            try:
                text = page.locator('body').inner_text(timeout=3000)
            except:
                pass
            found = re.findall(r'tiktok\.com/@([A-Za-z0-9._-]+)', html + text)
            profiles.update(p for p in found if len(p) > 2)

            if 'unusual traffic' in text.lower():
                print('    [CAPTCHA detected, stopping this query]')
                return profiles
        except:
            pass
        time.sleep(random.uniform(1.5, 3.0))
    return profiles


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--target", type=int, default=1000)
    parser.add_argument("--existing", type=str, default="", help="CSV with existing emails to skip")
    args = parser.parse_args()

    existing_emails = set()
    existing_users = set()
    if args.existing and Path(args.existing).exists():
        with open(args.existing, 'r') as f:
            for row in csv.DictReader(f):
                e = row.get('Email', '').lower()
                u = row.get('Username', '').lower()
                if e:
                    existing_emails.add(e)
                if u:
                    existing_users.add(u)
        print(f'Loaded {len(existing_emails)} existing emails, {len(existing_users)} existing users')

    queries = [
        'site:tiktok.com "@gmail.com" ugc creator email',
        'site:tiktok.com "@gmail.com" collab brand deals',
        'site:tiktok.com "@gmail.com" influencer partnership',
        'site:tiktok.com "@gmail.com" sponsorship business',
        'site:tiktok.com "@gmail.com" beauty fashion lifestyle',
        'site:tiktok.com "@gmail.com" travel food fitness',
        'site:tiktok.com "@gmail.com" tech gaming crypto',
        'site:tiktok.com "@gmail.com" mom parent family',
        'site:tiktok.com "@gmail.com" dance music art',
        'site:tiktok.com "@gmail.com" product review unboxing',
        'site:tiktok.com "@gmail.com" skincare makeup hair',
        'site:tiktok.com "@gmail.com" photography creative',
        'site:tiktok.com "@gmail.com" motivation business',
        'site:tiktok.com "@gmail.com" micro nano influencer',
        'site:tiktok.com "outlook.com" ugc creator collab',
        'site:tiktok.com "yahoo.com" ugc creator collab',
        'site:tiktok.com "@gmail.com" "work with me"',
        'site:tiktok.com "@gmail.com" lets collab',
        'site:tiktok.com "@gmail.com" "open for"',
        'site:tiktok.com "@gmail.com" "dm for"',
        'site:tiktok.com "@gmail.com" pets dogs cats',
        'site:tiktok.com "@gmail.com" fitness gym workout',
        'site:tiktok.com "@gmail.com" food recipe cooking',
        'site:tiktok.com "@gmail.com" travel vlog adventure',
        'site:tiktok.com "@gmail.com" style outfit ootd',
        'site:tiktok.com "@gmail.com" home decor interior',
        'site:tiktok.com "@gmail.com" finance money investing',
        'site:tiktok.com "@gmail.com" education learning',
        'site:tiktok.com "@gmail.com" health wellness mindful',
        'site:tiktok.com "@gmail.com" comedy funny humor',
    ]

    all_profiles = set()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=True,
            args=['--disable-blink-features=AutomationControlled', '--no-sandbox']
        )

        print(f'=== Phase 1: Collecting profiles ({len(queries)} queries) ===')
        for qi, q in enumerate(queries):
            ua = random.choice(USER_AGENTS)
            context = browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                locale='en-US',
                user_agent=ua,
            )
            page = context.new_page()
            page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

            profiles = google_search(page, q, max_pages=3)
            new_count = len(profiles - all_profiles - existing_users)
            all_profiles.update(profiles)
            context.close()

            print(f'  Q{qi+1}/{len(queries)}: +{new_count} new = {len(all_profiles)} total', flush=True)
            time.sleep(random.uniform(2.0, 4.0))

            if len(all_profiles) >= args.target * 3:
                print(f'  Enough profiles collected, moving to extraction')
                break

        profiles_to_check = [p for p in sorted(all_profiles) if p.lower() not in existing_users]
        print(f'\n=== Phase 2: Extracting emails from {len(profiles_to_check)} profiles ===')

        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        fieldnames = ['Username', 'Email', 'Phone_WhatsApp', 'Bio', 'Platform_Source',
                       'Profile_URL', 'Post_URL', 'Source_Topic', 'Relevance_Status']

        emails_found = len(existing_emails)
        consecutive_empty = 0

        with output_path.open('w', newline='', encoding='utf-8') as dst:
            writer = csv.DictWriter(dst, fieldnames=fieldnames)
            writer.writeheader()

            for i, username in enumerate(profiles_to_check):
                if emails_found >= args.target:
                    print(f'\nTarget reached: {emails_found} emails!')
                    break

                if consecutive_empty >= 20:
                    print(f'\n  [20 empty in a row, pausing 30s...]')
                    time.sleep(30)
                    consecutive_empty = 0
                    # Rotate user agent
                    context = browser.new_context(
                        viewport={'width': 1920, 'height': 1080},
                        locale='en-US',
                        user_agent=random.choice(USER_AGENTS),
                    )
                    page = context.new_page()
                    page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

                email, bio = scrape_profile(page, username)
                if email:
                    emails_found += 1
                    consecutive_empty = 0
                else:
                    consecutive_empty += 1

                writer.writerow({
                    'Username': username,
                    'Email': email,
                    'Phone_WhatsApp': '',
                    'Bio': bio[:300],
                    'Platform_Source': 'tiktok',
                    'Profile_URL': f'https://www.tiktok.com/@{username}',
                    'Post_URL': '',
                    'Source_Topic': 'google_search',
                    'Relevance_Status': 'unreviewed',
                })
                dst.flush()

                marker = f'email={email}' if email else '-'
                print(f'  {i+1}/{len(profiles_to_check)} @{username}: {marker} [{emails_found}/{args.target}]', flush=True)
                time.sleep(random.uniform(1.0, 2.5))

        print(f'\n=== Done ===')
        print(f'Total emails: {emails_found}')
        print(f'Output: {output_path}')
        browser.close()


if __name__ == '__main__':
    main()
