import csv
import random
import re
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

FAKE = {'u002f@', 'example.com', 'domain.com', 'test.com'}
EMAIL_RE = re.compile(r'^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$', re.I)

GOOGLE_DOMAINS = [
    'www.google.com', 'www.google.co.uk', 'www.google.com.au',
    'www.google.ca', 'www.google.de', 'www.google.fr',
    'www.google.co.in', 'www.google.co.jp', 'www.google.com.br',
]

USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:136.0) Gecko/20100101 Firefox/136.0',
]

def is_valid_email(e):
    e = e.strip().lower()
    if not EMAIL_RE.match(e): return False
    if any(p in e for p in FAKE): return False
    local, domain = e.split('@', 1)
    return len(local) >= 3 and len(domain) >= 4

def scrape_profile(page, username):
    try:
        page.goto(f'https://www.tiktok.com/@{username}', wait_until='domcontentloaded', timeout=20000)
        page.wait_for_timeout(3500)
        html = page.content()
        text = ''
        try: text = page.locator('body').inner_text(timeout=3000)
        except: pass
        raw = re.findall(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', html + ' ' + text, re.I)
        valid = [e.lower() for e in raw if is_valid_email(e)]
        return list(set(valid))[0] if valid else ''
    except:
        return ''

def google_search分散(page, query, domain='www.google.com', max_pages=2):
    profiles = set()
    for pg in range(max_pages):
        try:
            url = f'https://{domain}/search?q={query.replace(" ", "+")}&start={pg*10}&num=10&hl=en'
            page.goto(url, wait_until='domcontentloaded', timeout=15000)
            page.wait_for_timeout(random.uniform(2500, 4500) / 1000)
            html = page.content()
            text = ''
            try: text = page.locator('body').inner_text(timeout=3000)
            except: pass
            found = re.findall(r'tiktok\.com/@([A-Za-z0-9._-]+)', html + text)
            profiles.update(p for p in found if len(p) > 2)
            if 'unusual traffic' in text.lower() or 'captcha' in text.lower():
                return profiles, 'captcha'
        except: pass
        time.sleep(random.uniform(2.0, 4.0))
    return profiles, 'ok'

def main():
    target = 1000
    existing_path = 'outputs/all_scraped_clean.csv'
    output_path = 'outputs/scrape_batch2.csv'

    existing_emails = set()
    existing_users = set()
    if Path(existing_path).exists():
        with open(existing_path) as f:
            for row in csv.DictReader(f):
                e = (row.get('Email') or '').strip().lower()
                u = (row.get('Username') or '').lower()
                if e and is_valid_email(e): existing_emails.add(e)
                if u: existing_users.add(u)
    print(f'Existing: {len(existing_emails)} emails')

    queries = [
        'site:tiktok.com "@gmail.com" ugc creator email collab',
        'site:tiktok.com "@gmail.com" brand deals partnership creator',
        'site:tiktok.com "@gmail.com" influencer sponsorship business',
        'site:tiktok.com "@gmail.com" beauty lifestyle fashion creator',
        'site:tiktok.com "@gmail.com" travel food fitness creator',
        'site:tiktok.com "@gmail.com" tech gaming music creator',
        'site:tiktok.com "@gmail.com" mom parent family creator',
        'site:tiktok.com "@gmail.com" dance art photography creator',
        'site:tiktok.com "@gmail.com" review unboxing product creator',
        'site:tiktok.com "@gmail.com" skincare makeup hair creator',
        'site:tiktok.com "@gmail.com" finance investing money creator',
        'site:tiktok.com "@gmail.com" education teacher learning',
        'site:tiktok.com "@gmail.com" comedy humor skit content',
        'site:tiktok.com "@gmail.com" pet animal dog cat creator',
        'site:tiktok.com "@gmail.com" yoga wellness health mindful',
        'site:tiktok.com "outlook.com" ugc creator collab contact',
        'site:tiktok.com "yahoo.com" ugc creator collab contact',
        'site:tiktok.com "@gmail.com" lets collab work together',
        'site:tiktok.com "@gmail.com" open for collab brand deal',
        'site:tiktok.com "@gmail.com" dm email contact collab',
        'site:tiktok.com "@gmail.com" lifestyle content creator',
        'site:tiktok.com "@gmail.com" food blogger recipe creator',
        'site:tiktok.com "@gmail.com" travel blogger vlogger',
        'site:tiktok.com "@gmail.com" fitness coach trainer',
        'site:tiktok.com "@gmail.com" makeup artist beauty guru',
        'site:tiktok.com "@gmail.com" hair stylist barber',
        'site:tiktok.com "@gmail.com" nail artist manicure',
        'site:tiktok.com "@gmail.com" photographer videographer',
        'site:tiktok.com "@gmail.com" graphic designer artist',
        'site:tiktok.com "@gmail.com" music producer DJ artist',
        'site:tiktok.com "@gmail.com" chef cook baker food',
        'site:tiktok.com "@gmail.com" gardener plant home',
        'site:tiktok.com "@gmail.com" gamer streamer esports',
        'site:tiktok.com "@gmail.com" book reviewer author',
        'site:tiktok.com "@gmail.com" podcast host interviewer',
        'site:tiktok.com "@gmail.com" event planner wedding',
        'site:tiktok.com "@gmail.com" real estate agent property',
        'site:tiktok.com "@gmail.com" lawyer attorney legal',
        'site:tiktok.com "@gmail.com" doctor nurse health',
        'site:tiktok.com "@gmail.com" therapist counselor coach',
    ]

    all_profiles = set()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=['--disable-blink-features=AutomationControlled', '--no-sandbox'])

        print(f'=== Collecting profiles (40 queries x 9 domains) ===')
        batch_num = 0
        for qi, q in enumerate(queries):
            domain = GOOGLE_DOMAINS[qi % len(GOOGLE_DOMAINS)]
            ua = random.choice(USER_AGENTS)
            ctx = browser.new_context(viewport={'width': 1920, 'height': 1080}, locale='en-US', user_agent=ua)
            page = ctx.new_page()
            page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

            profiles, status = google_search分散(page, q, domain, max_pages=2)
            new = len(profiles - all_profiles - existing_users)
            all_profiles.update(profiles)
            ctx.close()

            marker = 'CAPTCHA' if status == 'captcha' else f'+{new}'
            print(f'  Q{qi+1}/40 [{domain}]: {marker} = {len(all_profiles)} total', flush=True)

            delay = random.uniform(5.0, 10.0) if status != 'captcha' else random.uniform(15.0, 25.0)
            time.sleep(delay)

            if (qi + 1) % 10 == 0:
                profiles_to_check = [p for p in sorted(all_profiles) if p.lower() not in existing_users]
                print(f'\n  --- Batch checkpoint: {len(profiles_to_check)} new profiles, extracting emails ---')
                
                ctx2 = browser.new_context(viewport={'width': 1920, 'height': 1080}, locale='en-US', user_agent=random.choice(USER_AGENTS))
                page2 = ctx2.new_page()
                page2.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')
                
                batch_emails = 0
                for u in profiles_to_check[:100]:
                    if len(existing_emails) + batch_emails >= target:
                        break
                    email = scrape_profile(page2, u)
                    if email and email not in existing_emails:
                        existing_emails.add(email)
                        existing_users.add(u.lower())
                        batch_emails += 1
                    time.sleep(random.uniform(1.5, 2.5))
                
                ctx2.close()
                print(f'  --- Batch found {batch_emails} new emails (total: {len(existing_emails)}) ---\n')
                time.sleep(random.uniform(5.0, 10.0))

        # Final extraction
        profiles_to_check = [p for p in sorted(all_profiles) if p.lower() not in existing_users]
        print(f'\n=== Final extraction: {len(profiles_to_check)} profiles ===')

        ctx = browser.new_context(viewport={'width': 1920, 'height': 1080}, locale='en-US', user_agent=random.choice(USER_AGENTS))
        page = ctx.new_page()
        page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

        with open(output_path, 'w', newline='', encoding='utf-8') as dst:
            writer = csv.DictWriter(dst, fieldnames=['Username', 'Email', 'Phone_WhatsApp', 'Bio', 'Platform_Source', 'Profile_URL', 'Post_URL', 'Source_Topic', 'Relevance_Status'])
            writer.writeheader()
            empty_streak = 0
            for i, u in enumerate(profiles_to_check):
                if len(existing_emails) >= target:
                    break
                if empty_streak >= 25:
                    time.sleep(60)
                    empty_streak = 0
                    ctx.close()
                    ctx = browser.new_context(viewport={'width': 1920, 'height': 1080}, locale='en-US', user_agent=random.choice(USER_AGENTS))
                    page = ctx.new_page()
                    page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

                email = scrape_profile(page, u)
                if email and email not in existing_emails:
                    existing_emails.add(email)
                    existing_users.add(u.lower())
                    empty_streak = 0
                else:
                    empty_streak += 1

                writer.writerow({'Username': u, 'Email': email if email and email in existing_emails else '', 'Phone_WhatsApp': '', 'Bio': '', 'Platform_Source': 'tiktok', 'Profile_URL': f'https://www.tiktok.com/@{u}', 'Post_URL': '', 'Source_Topic': 'multi_engine', 'Relevance_Status': 'unreviewed'})
                dst.flush()
                m = f'e={email}' if email and email in existing_emails else '-'
                print(f'  {i+1}/{len(profiles_to_check)} @{u}: {m} [{len(existing_emails)}/{target}]', flush=True)
                time.sleep(random.uniform(1.5, 2.5))

        browser.close()
    print(f'\n=== DONE: {len(existing_emails)} total emails ===')

if __name__ == '__main__':
    main()
