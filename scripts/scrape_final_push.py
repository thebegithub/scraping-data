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
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:136.0) Gecko/20100101 Firefox/136.0',
]

def is_valid(e):
    e = e.strip().lower()
    if not EMAIL_RE.match(e): return False
    if any(p in e for p in FAKE): return False
    local, domain = e.split('@', 1)
    return len(local) >= 3 and len(domain) >= 4

def search_google(page, query, start=0):
    profiles = set()
    emails = set()
    try:
        url = f'https://www.google.com/search?q={query.replace(" ", "+")}&start={start}&num=10&hl=en&gl=us'
        page.goto(url, wait_until='domcontentloaded', timeout=15000)
        page.wait_for_timeout(random.uniform(2000, 3500) / 1000)
        html = page.content()
        text = ''
        try:
            text = page.locator('body').inner_text(timeout=3000)
        except:
            pass
        combined = html + ' ' + text
        found = re.findall(r'tiktok\.com/@([A-Za-z0-9._-]+)', combined)
        profiles.update(p for p in found if len(p) > 2)
        raw_emails = re.findall(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', combined, re.I)
        emails.update(e.lower() for e in raw_emails if is_valid(e))
        if 'unusual traffic' in text.lower() or 'captcha' in text.lower():
            return profiles, emails, 'captcha'
    except:
        pass
    return profiles, emails, 'ok'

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
    existing_users = set()
    unified_path = 'all_emails_unified.csv'
    if Path(unified_path).exists():
        with open(unified_path) as f:
            for line in f:
                e = line.strip().lower()
                if is_valid(e):
                    existing_emails.add(e)
    print(f'Existing emails: {len(existing_emails)}')

    # Get existing profiles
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
        'site:tiktok.com "@gmail.com" micro nano influencer',
        'site:tiktok.com "outlook.com" ugc creator collab',
        'site:tiktok.com "yahoo.com" ugc creator collab',
        'site:tiktok.com "@gmail.com" lets collab work together',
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
        'tiktok.com bio "@gmail.com" email contact collab open',
        'tiktok.com bio "outlook.com" email collab contact',
        'tiktok profile "@gmail.com" business inquiry',
        'tiktok creator email "@gmail.com" open for collab',
        'tiktok influencer "@gmail.com" brand deal contact',
        'site:tiktok.com "@hotmail.com" creator collab email',
    ]

    all_profiles = set()
    all_search_emails = set()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=True,
            args=['--disable-blink-features=AutomationControlled', '--no-sandbox', '--disable-dev-shm-usage']
        )

        # Phase 1: Search
        print(f'\n=== Phase 1: Search ({len(queries)} queries) ===')
        captcha_count = 0
        for qi, q in enumerate(queries):
            if captcha_count >= 3:
                print(f'\n  [3 CAPTCHAs, switching to profile scraping]')
                break

            ctx = browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                locale='en-US',
                user_agent=random.choice(UA),
            )
            page = ctx.new_page()
            page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

            profiles, emails, status = search_google(page, q, start=0)
            new_p = len(profiles - all_profiles - existing_users)
            new_e = len(emails - existing_emails - all_search_emails)
            all_profiles.update(profiles)
            all_search_emails.update(emails)
            ctx.close()

            if status == 'captcha':
                captcha_count += 1
                print(f'  Q{qi+1}: CAPTCHA ({captcha_count}/3)')
            else:
                captcha_count = max(0, captcha_count - 1)
                print(f'  Q{qi+1}/{len(queries)}: +{new_p} profiles ({len(all_profiles)}), +{new_e} emails ({len(all_search_emails)})', flush=True)

            time.sleep(random.uniform(3, 6))

        # Phase 2: Scrape profiles
        profiles_to_check = [p for p in sorted(all_profiles) if p not in existing_users]
        print(f'\n=== Phase 2: Scrape {len(profiles_to_check)} profiles ===')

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
                    print(f'\nTarget reached: {total} emails!')
                    break

                if empty_streak >= 25:
                    print(f'\n  [25 empty, waiting 30s + new context]')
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

    # Write emails from search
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
