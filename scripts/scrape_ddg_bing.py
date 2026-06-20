import csv
import re
import time
import sys
import random
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("pip install playwright && playwright install chromium")
    sys.exit(1)

FAKE = {'u002f@', 'example.com', 'domain.com', 'test.com', 'email@example', 'user@domain'}
EMAIL_RE = re.compile(r'^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$', re.I)

UA = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:136.0) Gecko/20100101 Firefox/136.0',
]

def is_valid(e):
    e = e.strip().lower()
    if not EMAIL_RE.match(e): return False
    if any(p in e for p in FAKE): return False
    local, domain = e.split('@', 1)
    return len(local) >= 3 and len(domain) >= 4

def search_ddg(page, query):
    profiles = set()
    emails = set()
    try:
        url = f'https://html.duckduckgo.com/html/?q={query.replace(" ", "+")}'
        page.goto(url, wait_until='domcontentloaded', timeout=15000)
        page.wait_for_timeout(2000)
        html = page.content()
        text = ''
        try:
            text = page.locator('body').inner_text(timeout=3000)
        except:
            pass
        combined = html + ' ' + text
        found = re.findall(r'tiktok\.com/@([A-Za-z0-9._-]+)', combined)
        profiles.update(p for p in found if len(p) > 2)
        raw = re.findall(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', combined, re.I)
        emails.update(e.lower() for e in raw if is_valid(e))
    except:
        pass
    return profiles, emails

def search_bing(page, query):
    profiles = set()
    emails = set()
    try:
        url = f'https://www.bing.com/search?q={query.replace(" ", "+")}'
        page.goto(url, wait_until='domcontentloaded', timeout=15000)
        page.wait_for_timeout(2000)
        html = page.content()
        text = ''
        try:
            text = page.locator('body').inner_text(timeout=3000)
        except:
            pass
        combined = html + ' ' + text
        found = re.findall(r'tiktok\.com/@([A-Za-z0-9._-]+)', combined)
        profiles.update(p for p in found if len(p) > 2)
        raw = re.findall(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', combined, re.I)
        emails.update(e.lower() for e in raw if is_valid(e))
    except:
        pass
    return profiles, emails

def search_yandex(page, query):
    profiles = set()
    emails = set()
    try:
        url = f'https://yandex.com/search/?text={query.replace(" ", "+")}'
        page.goto(url, wait_until='domcontentloaded', timeout=15000)
        page.wait_for_timeout(2000)
        html = page.content()
        text = ''
        try:
            text = page.locator('body').inner_text(timeout=3000)
        except:
            pass
        combined = html + ' ' + text
        found = re.findall(r'tiktok\.com/@([A-Za-z0-9._-]+)', combined)
        profiles.update(p for p in found if len(p) > 2)
        raw = re.findall(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', combined, re.I)
        emails.update(e.lower() for e in raw if is_valid(e))
    except:
        pass
    return profiles, emails

def scrape_tiktok(page, username):
    try:
        page.goto(f'https://www.tiktok.com/@{username}', wait_until='domcontentloaded', timeout=20000)
        page.wait_for_timeout(4000)
        html = page.content()
        text = ''
        try:
            text = page.locator('body').inner_text(timeout=3000)
        except:
            pass
        combined = html + ' ' + text
        raw = re.findall(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', combined, re.I)
        valid = list(set(e.lower() for e in raw if is_valid(e)))
        return valid[0] if valid else ''
    except:
        return ''

def main():
    existing_emails = set()
    unified_path = 'all_emails_unified.csv'
    if Path(unified_path).exists():
        with open(unified_path) as f:
            for line in f:
                e = line.strip().lower()
                if is_valid(e):
                    existing_emails.add(e)
    print(f'Existing emails: {len(existing_emails)}')

    existing_users = set()
    for f in Path('outputs').glob('discovered_tiktok_profiles*.csv'):
        try:
            with open(f) as fh:
                reader = csv.DictReader(fh)
                for row in reader:
                    u = (row.get('Username') or row.get('username') or '').lower()
                    if u and len(u) > 2:
                        existing_users.add(u)
        except:
            pass

    queries = [
        'site:tiktok.com "@gmail.com" ugc creator email collab',
        'site:tiktok.com "@gmail.com" brand deals sponsorship',
        'site:tiktok.com "@gmail.com" influencer partnership email',
        'site:tiktok.com "@gmail.com" beauty fashion lifestyle creator',
        'site:tiktok.com "@gmail.com" travel food fitness creator',
        'site:tiktok.com "@gmail.com" tech gaming crypto creator',
        'site:tiktok.com "@gmail.com" mom parent family creator',
        'site:tiktok.com "@gmail.com" dance music art creator',
        'site:tiktok.com "@gmail.com" product review unboxing',
        'site:tiktok.com "@gmail.com" skincare makeup hair nails',
        'site:tiktok.com "@gmail.com" photography creative design',
        'site:tiktok.com "@gmail.com" motivation business entrepreneur',
        'site:tiktok.com "outlook.com" ugc creator collab',
        'site:tiktok.com "yahoo.com" ugc creator collab',
        'site:tiktok.com "@gmail.com" lets collab work together',
        'site:tiktok.com "@gmail.com" fitness gym workout health',
        'site:tiktok.com "@gmail.com" food recipe cooking chef',
        'site:tiktok.com "@gmail.com" travel vlog adventure',
        'site:tiktok.com "@gmail.com" finance money investing',
        'site:tiktok.com "@gmail.com" comedy humor skit content',
        'site:tiktok.com "@gmail.com" yoga meditation wellness',
        'site:tiktok.com "@gmail.com" car automotive motorcycle',
        'site:tiktok.com "@gmail.com" sports basketball football',
        'site:tiktok.com "@gmail.com" podcast interview host',
        'site:tiktok.com "@gmail.com" wedding event planner',
        'tiktok bio "@gmail.com" email contact collab',
        'tiktok bio "outlook.com" email collab',
        'tiktok profile "@gmail.com" business inquiry',
        'tiktok creator "@gmail.com" open for collab',
        'tiktok influencer "@gmail.com" brand deal',
        'site:tiktok.com "@hotmail.com" creator collab',
        'site:tiktok.com "@gmail.com" nail art salon',
        'site:tiktok.com "@gmail.com" barber hairdresser',
        'site:tiktok.com "@gmail.com" real estate agent',
        'site:tiktok.com "@gmail.com" lawyer attorney',
        'site:tiktok.com "@gmail.com" doctor nurse health',
        'site:tiktok.com "@gmail.com" therapist counselor',
        'site:tiktok.com "@gmail.com" vegan plant based',
        'site:tiktok.com "@gmail.com" sustainable eco friendly',
        'site:tiktok.com "@gmail.com" vintage thrift resale',
    ]

    all_profiles = set()
    all_search_emails = set()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=True,
            args=['--disable-blink-features=AutomationControlled', '--no-sandbox', '--disable-dev-shm-usage']
        )

        print(f'\n=== Phase 1: DDG + Bing + Yandex Search ===')
        engines = [
            ('DDG', search_ddg),
            ('Bing', search_bing),
            ('Yandex', search_yandex),
        ]

        for qi, q in enumerate(queries):
            engine_name, search_fn = engines[qi % len(engines)]

            ctx = browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                locale='en-US',
                user_agent=random.choice(UA),
            )
            page = ctx.new_page()
            page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

            profiles, emails = search_fn(page, q)
            new_p = len(profiles - all_profiles - existing_users)
            new_e = len(emails - existing_emails - all_search_emails)
            all_profiles.update(profiles)
            all_search_emails.update(emails)
            ctx.close()

            print(f'  Q{qi+1}/{len(queries)} [{engine_name}]: +{new_p}p +{new_e}e = {len(all_profiles)}p {len(all_search_emails)}e', flush=True)
            time.sleep(random.uniform(2, 4))

        profiles_to_check = [p for p in sorted(all_profiles) if p not in existing_users]
        print(f'\n=== Phase 2: Scrape {len(profiles_to_check)} TikTok profiles ===')

        output_path = 'outputs/scrape_final_push.csv'
        new_emails = 0
        empty_streak = 0

        ctx = browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            locale='en-US',
            user_agent=random.choice(UA),
        )
        page = ctx.new_page()
        page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Username', 'Email', 'Source'])

            for i, username in enumerate(profiles_to_check):
                total = len(existing_emails) + new_emails
                if total >= 3000:
                    print(f'\nTarget reached: {total}!')
                    break

                if empty_streak >= 25:
                    print(f'\n  [25 empty, waiting 30s]')
                    time.sleep(30)
                    ctx.close()
                    ctx = browser.new_context(
                        viewport={'width': 1920, 'height': 1080},
                        locale='en-US',
                        user_agent=random.choice(UA),
                    )
                    page = ctx.new_page()
                    page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')
                    empty_streak = 0

                email = scrape_tiktok(page, username)
                if email and email not in existing_emails:
                    existing_emails.add(email)
                    new_emails += 1
                    empty_streak = 0
                    marker = f'FOUND: {email}'
                else:
                    empty_streak += 1
                    marker = '-'

                writer.writerow([username, email, 'tiktok_profile'])
                f.flush()

                if (i + 1) % 10 == 0 or email:
                    print(f'  {i+1}/{len(profiles_to_check)} @{username}: {marker} [{len(existing_emails)}/3000]', flush=True)

                time.sleep(random.uniform(1.5, 3))

        ctx.close()
        browser.close()

    for e in all_search_emails:
        if e not in existing_emails:
            existing_emails.add(e)

    with open(unified_path, 'w') as f:
        for e in sorted(existing_emails):
            f.write(e + '\n')

    print(f'\n=== DONE ===')
    print(f'New from profiles: {new_emails}')
    print(f'New from search: {len(all_search_emails)}')
    print(f'Total: {len(existing_emails)}')

if __name__ == '__main__':
    main()
