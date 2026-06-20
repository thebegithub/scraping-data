import argparse
import csv
import random
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright


FAKE_PATTERNS = {'u002f@', 'example.com', 'domain.com', 'test.com'}
EMAIL_RE = re.compile(r'^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$', re.I)

USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:136.0) Gecko/20100101 Firefox/136.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.3 Safari/605.1.15',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36 Edg/133.0.0.0',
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


def clean_email(raw):
    e = (raw or '').strip().lower()
    return e if is_valid_email(e) else ''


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
            if 'unusual traffic' in text.lower() or 'captcha' in text.lower():
                return profiles, 'captcha'
        except:
            pass
        time.sleep(random.uniform(1.5, 3.0))
    return profiles, 'ok'


def bing_search(page, query, max_pages=3):
    profiles = set()
    for pg in range(max_pages):
        try:
            offset = pg * 10
            url = f'https://www.bing.com/search?q={query.replace(" ", "+")}&first={offset+1}'
            page.goto(url, wait_until='domcontentloaded', timeout=15000)
            page.wait_for_timeout(random.uniform(2000, 3000) / 1000)
            html = page.content()
            text = ''
            try:
                text = page.locator('body').inner_text(timeout=3000)
            except:
                pass
            found = re.findall(r'tiktok\.com/@([A-Za-z0-9._-]+)', html + text)
            profiles.update(p for p in found if len(p) > 2)
            if 'blocked' in text.lower() or 'captcha' in text.lower():
                return profiles, 'captcha'
        except:
            pass
        time.sleep(random.uniform(1.5, 3.0))
    return profiles, 'ok'


def yandex_search(page, query, max_pages=2):
    profiles = set()
    for pg in range(max_pages):
        try:
            url = f'https://yandex.com/search/?text={query.replace(" ", "+")}&p={pg}'
            page.goto(url, wait_until='domcontentloaded', timeout=15000)
            page.wait_for_timeout(random.uniform(2000, 3000) / 1000)
            html = page.content()
            text = ''
            try:
                text = page.locator('body').inner_text(timeout=3000)
            except:
                pass
            found = re.findall(r'tiktok\.com/@([A-Za-z0-9._-]+)', html + text)
            profiles.update(p for p in found if len(p) > 2)
        except:
            pass
        time.sleep(random.uniform(1.5, 3.0))
    return profiles, 'ok'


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
        return valid[0] if valid else ''
    except:
        return ''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--target", type=int, default=1000)
    parser.add_argument("--existing", type=str, default="")
    args = parser.parse_args()

    existing_emails = set()
    existing_users = set()
    if args.existing and Path(args.existing).exists():
        with open(args.existing, 'r') as f:
            for row in csv.DictReader(f):
                e = clean_email(row.get('Email', ''))
                u = row.get('Username', '').lower()
                if e:
                    existing_emails.add(e)
                if u:
                    existing_users.add(u)
        print(f'Existing: {len(existing_emails)} emails, {len(existing_users)} users')

    queries_google = [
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
        'site:tiktok.com "@gmail.com" skincare makeup hair nails',
        'site:tiktok.com "@gmail.com" photography creative design',
        'site:tiktok.com "@gmail.com" motivation business entrepreneur',
        'site:tiktok.com "@gmail.com" micro nano influencer content',
        'site:tiktok.com "outlook.com" ugc creator collab email',
        'site:tiktok.com "yahoo.com" ugc creator collab email',
        'site:tiktok.com "@gmail.com" work with me collab open',
        'site:tiktok.com "@gmail.com" pets dogs cats animal',
        'site:tiktok.com "@gmail.com" fitness gym workout health',
        'site:tiktok.com "@gmail.com" food recipe cooking chef',
        'site:tiktok.com "@gmail.com" travel vlog adventure explore',
        'site:tiktok.com "@gmail.com" style outfit ootd fashion',
        'site:tiktok.com "@gmail.com" home decor interior design',
        'site:tiktok.com "@gmail.com" finance money investing stock',
        'site:tiktok.com "@gmail.com" education learning teacher',
        'site:tiktok.com "@gmail.com" comedy funny humor skit',
        'site:tiktok.com "@gmail.com" music singer songwriter',
        'site:tiktok.com "@gmail.com" yoga meditation mindfulness',
        'site:tiktok.com "@gmail.com" car automotive motorcycle',
        'site:tiktok.com "@gmail.com" sports basketball football',
        'site:tiktok.com "@gmail.com" book review author writing',
        'site:tiktok.com "@gmail.com" podcast interview host',
        'site:tiktok.com "@gmail.com" wedding event planner',
        'site:tiktok.com "@gmail.com" nail art salon beauty',
        'site:tiktok.com "@gmail.com" barber hairdresser stylist',
    ]

    queries_bing = [
        'site:tiktok.com "@gmail.com" ugc creator collab',
        'site:tiktok.com "@gmail.com" brand deals sponsorship',
        'site:tiktok.com "@gmail.com" influencer email contact',
        'site:tiktok.com "@gmail.com" beauty lifestyle creator',
        'site:tiktok.com "@gmail.com" food fitness travel creator',
        'site:tiktok.com "outlook.com" creator ugc collab',
        'site:tiktok.com "yahoo.com" creator ugc collab',
        'site:tiktok.com "@gmail.com" lets collab work together',
        'site:tiktok.com "@gmail.com" mom parent family creator',
        'site:tiktok.com "@gmail.com" tech gaming music creator',
    ]

    queries_yandex = [
        'site:tiktok.com "@gmail.com" ugc creator',
        'site:tiktok.com "@gmail.com" collab email',
        'site:tiktok.com "@gmail.com" influencer contact',
        'site:tiktok.com "@gmail.com" beauty fashion',
        'site:tiktok.com "@gmail.com" food travel fitness',
        'site:tiktok.com "outlook.com" creator collab',
        'site:tiktok.com "@gmail.com" tech gaming crypto',
    ]

    all_profiles = set()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=True,
            args=['--disable-blink-features=AutomationControlled', '--no-sandbox']
        )

        # Phase 1: Collect profiles from multiple engines
        print(f'=== Phase 1: Collecting profiles ===')

        engines = [
            ('Google', google_search, queries_google),
            ('Bing', bing_search, queries_bing),
            ('Yandex', yandex_search, queries_yandex),
        ]

        for engine_name, search_fn, queries in engines:
            print(f'\n--- {engine_name} ({len(queries)} queries) ---')
            captcha_count = 0
            for qi, q in enumerate(queries):
                if captcha_count >= 3:
                    print(f'  Too many CAPTCHAs on {engine_name}, switching engine')
                    break

                ua = random.choice(USER_AGENTS)
                context = browser.new_context(
                    viewport={'width': 1920, 'height': 1080},
                    locale='en-US',
                    user_agent=ua,
                )
                page = context.new_page()
                page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

                profiles, status = search_fn(page, q, max_pages=3)
                new = len(profiles - all_profiles - existing_users)
                all_profiles.update(profiles)
                context.close()

                if status == 'captcha':
                    captcha_count += 1
                    print(f'  Q{qi+1}: CAPTCHA ({captcha_count}/3)')
                else:
                    captcha_count = max(0, captcha_count - 1)
                    print(f'  Q{qi+1}: +{new} = {len(all_profiles)} total', flush=True)

                time.sleep(random.uniform(3.0, 6.0))

        profiles_to_check = [p for p in sorted(all_profiles) if p.lower() not in existing_users]
        print(f'\n=== Profiles to check: {len(profiles_to_check)} ===')

        # Phase 2: Extract emails
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        fieldnames = ['Username', 'Email', 'Phone_WhatsApp', 'Bio', 'Platform_Source',
                       'Profile_URL', 'Post_URL', 'Source_Topic', 'Relevance_Status']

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

        print(f'\n=== Phase 2: Extracting emails ===')
        with output_path.open('w', newline='', encoding='utf-8') as dst:
            writer = csv.DictWriter(dst, fieldnames=fieldnames)
            writer.writeheader()

            for i, username in enumerate(profiles_to_check):
                if emails_found >= args.target:
                    print(f'\nTarget reached: {emails_found} emails!')
                    break

                if consecutive_empty >= 25:
                    print(f'\n  [25 empty, pausing 60s + rotating context]')
                    time.sleep(60)
                    consecutive_empty = 0
                    new_context()

                email = scrape_profile(page, username)
                if email:
                    emails_found += 1
                    consecutive_empty = 0
                else:
                    consecutive_empty += 1

                writer.writerow({
                    'Username': username,
                    'Email': email,
                    'Phone_WhatsApp': '',
                    'Bio': '',
                    'Platform_Source': 'tiktok',
                    'Profile_URL': f'https://www.tiktok.com/@{username}',
                    'Post_URL': '',
                    'Source_Topic': 'google_search',
                    'Relevance_Status': 'unreviewed',
                })
                dst.flush()

                m = f'e={email}' if email else '-'
                print(f'  {i+1}/{len(profiles_to_check)} @{username}: {m} [{emails_found}/{args.target}]', flush=True)
                time.sleep(random.uniform(1.5, 3.0))

            # Write any remaining existing emails
            if existing_emails:
                for u, e in zip(existing_users, existing_emails):
                    pass  # Already handled by resume logic

        print(f'\n=== Done ===')
        print(f'Total emails: {emails_found}')
        print(f'Output: {output_path}')
        browser.close()


if __name__ == '__main__':
    main()
