import csv
import random
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

FAKE = {'u002f@', 'example.com', 'domain.com', 'test.com'}
EMAIL_RE = re.compile(r'^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$', re.I)

UA = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:136.0) Gecko/20100101 Firefox/136.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.3 Safari/605.1.15',
]

def is_valid_email(e):
    e = e.strip().lower()
    if not EMAIL_RE.match(e): return False
    if any(p in e for p in FAKE): return False
    local, domain = e.split('@', 1)
    return len(local) >= 3 and len(domain) >= 4

def google_search(page, query, start=0):
    profiles = set()
    try:
        url = f'https://www.google.com/search?q={query.replace(" ", "+")}&start={start}&num=10&hl=en&gl=us'
        page.goto(url, wait_until='domcontentloaded', timeout=15000)
        page.wait_for_timeout(random.uniform(2500, 4000) / 1000)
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
    return profiles, 'ok'

def scrape_profile(page, username):
    try:
        page.goto(f'https://www.tiktok.com/@{username}', wait_until='domcontentloaded', timeout=20000)
        page.wait_for_timeout(4000)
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
    target = 1000
    existing_path = 'outputs/all_emails_merged.csv'
    output_path = 'outputs/reach_1k.csv'

    existing_emails = set()
    existing_users = set()
    if Path(existing_path).exists():
        with open(existing_path) as f:
            for row in csv.DictReader(f):
                e = (row.get('Email') or '').strip().lower()
                u = (row.get('Username') or '').lower()
                if e and is_valid_email(e): existing_emails.add(e)
                if u: existing_users.add(u)
    print(f'Starting with {len(existing_emails)} existing emails')

    # Massive list of unique queries - each one targets different niche + email provider
    queries = []
    niches = [
        'ugc creator', 'influencer', 'brand deals', 'collab', 'sponsorship',
        'beauty', 'fashion', 'lifestyle', 'travel', 'food', 'fitness',
        'tech', 'gaming', 'crypto', 'mom', 'parent', 'dance', 'music',
        'art', 'photography', 'product review', 'unboxing', 'skincare',
        'makeup', 'hair', 'nails', 'pets', 'dogs', 'cats',
        'motivation', 'business', 'entrepreneur', 'marketing',
        'micro influencer', 'nano influencer', 'content creator',
        'wedding', 'event planner', 'real estate', 'yoga',
        'podcast', 'book review', 'car', 'motorcycle',
        'cooking', 'baking', 'chef', 'restaurant',
        'home decor', 'interior design', 'DIY', 'craft',
        'sustainable', 'eco', 'vegan', 'plant based',
        'mental health', 'self care', 'meditation',
        'parenting', 'baby', 'toddler', 'family',
        'golf', 'tennis', 'running', 'hiking',
        'vintage', 'thrift', 'resale', 'fashion tips',
    ]
    providers = ['@gmail.com', 'outlook.com', 'yahoo.com', 'hotmail.com']
    actions = ['email', 'contact', 'collab', 'dm', 'business', 'work with me']

    for niche in niches:
        for prov in providers[:2]:  # gmail + outlook
            queries.append(f'site:tiktok.com "{prov}" "{niche}"')
        queries.append(f'site:tiktok.com "@gmail.com" "{niche}" email contact')
        queries.append(f'site:tiktok.com "@gmail.com" "{niche}" lets collab')

    random.shuffle(queries)
    queries = queries[:200]  # Cap at 200 unique queries

    all_profiles = set()
    captcha_count = 0
    batch_num = 0

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=True,
            args=['--disable-blink-features=AutomationControlled', '--no-sandbox']
        )

        print(f'=== Phase 1: Collecting profiles ({len(queries)} queries) ===')
        for qi, q in enumerate(queries):
            if captcha_count >= 5:
                print(f'\n  [5 CAPTCHAs - taking 5 minute break]')
                time.sleep(300)
                captcha_count = 0
                batch_num += 1

            ctx = browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                locale='en-US',
                user_agent=random.choice(UA),
            )
            page = ctx.new_page()
            page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

            # Try 2 pages per query
            for pg_start in [0, 10]:
                profiles, status = google_search(page, q, start=pg_start)
                new = len(profiles - all_profiles - existing_users)
                all_profiles.update(profiles)
                if status == 'captcha':
                    captcha_count += 1
                    break
                time.sleep(random.uniform(1, 2))

            ctx.close()

            if status == 'captcha':
                sys.stdout.write(f'\r  Q{qi+1}: CAPTCHA ({captcha_count}/5)')
            else:
                sys.stdout.write(f'\r  Q{qi+1}/{len(queries)}: +{new} = {len(all_profiles)} profiles')
            sys.stdout.flush()

            # Long delay between queries
            delay = random.uniform(8.0, 15.0) if status != 'captcha' else random.uniform(20.0, 40.0)
            time.sleep(delay)

            # Extract emails from every 20th batch
            if (qi + 1) % 20 == 0 or qi == len(queries) - 1:
                profiles_to_check = [p for p in sorted(all_profiles) if p.lower() not in existing_users]
                print(f'\n  --- Batch {batch_num}: Extracting from {len(profiles_to_check)} profiles ---')

                ctx2 = browser.new_context(
                    viewport={'width': 1920, 'height': 1080},
                    locale='en-US',
                    user_agent=random.choice(UA),
                )
                page2 = ctx2.new_page()
                page2.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

                batch_emails = 0
                empty = 0
                for u in profiles_to_check[:80]:
                    if len(existing_emails) + batch_emails >= target:
                        break
                    if empty >= 15:
                        time.sleep(30)
                        empty = 0

                    email = scrape_profile(page2, u)
                    if email and email not in existing_emails:
                        existing_emails.add(email)
                        existing_users.add(u.lower())
                        batch_emails += 1
                        empty = 0
                    else:
                        empty += 1
                    time.sleep(random.uniform(1.5, 2.5))

                ctx2.close()
                print(f'  --- Found {batch_emails} new emails (total: {len(existing_emails)}) ---\n')

                # Write progress
                with open(output_path, 'w', newline='', encoding='utf-8') as dst:
                    writer = csv.writer(dst)
                    writer.writerow(['Username', 'Email', 'Source'])
                    for e in sorted(existing_emails):
                        writer.writerow(['', e, 'scraping_session'])

                if len(existing_emails) >= target:
                    print(f'\nTARGET REACHED: {len(existing_emails)} emails!')
                    break

                time.sleep(random.uniform(10.0, 20.0))
                batch_num += 1

        browser.close()

    print(f'\n=== FINAL: {len(existing_emails)} emails ===')

if __name__ == '__main__':
    main()
