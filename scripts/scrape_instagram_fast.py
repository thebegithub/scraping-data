import csv
import random
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

csv.field_size_limit(10**7)

FAKE = {'u002f@', 'example.com', 'domain.com', 'test.com'}
EMAIL_RE = re.compile(r'^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$', re.I)

def is_valid_email(e):
    e = e.strip().lower()
    if not EMAIL_RE.match(e): return False
    if any(p in e for p in FAKE): return False
    local, domain = e.split('@', 1)
    return len(local) >= 3 and len(domain) >= 4

def brave_multi(page, queries):
    all_emails = set()
    all_profiles = set()
    for q in queries:
        try:
            url = f'https://search.brave.com/search?q={q.replace(" ", "+")}&source=web'
            page.goto(url, wait_until='domcontentloaded', timeout=20000)
            page.wait_for_timeout(3000)
            text = page.locator('body').inner_text(timeout=5000)
            html = page.content()
            raw = re.findall(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', text + ' ' + html, re.I)
            for e in raw:
                if is_valid_email(e):
                    all_emails.add(e.lower())
            found = re.findall(r'instagram\.com/([A-Za-z0-9._]+)', html)
            all_profiles.update(u.rstrip('/') for u in found if len(u) > 2 and u not in ('p', 'reel', 'stories', 'explore', 'accounts', 'direct', 'about', 'legal', 'privacy', 'terms', 'directory'))
        except:
            pass
        time.sleep(random.uniform(2.0, 3.5))
    return all_emails, all_profiles

def google_multi(page, queries):
    all_emails = set()
    all_profiles = set()
    captcha = 0
    for q in queries:
        if captcha >= 3:
            break
        try:
            url = f'https://www.google.com/search?q={q.replace(" ", "+")}&num=10&hl=en&gl=us'
            page.goto(url, wait_until='domcontentloaded', timeout=15000)
            page.wait_for_timeout(random.uniform(2500, 4000) / 1000)
            html = page.content()
            text = ''
            try:
                text = page.locator('body').inner_text(timeout=3000)
            except:
                pass
            raw = re.findall(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', html + ' ' + text, re.I)
            for e in raw:
                if is_valid_email(e):
                    all_emails.add(e.lower())
            found = re.findall(r'instagram\.com/([A-Za-z0-9._]+)', html + text)
            all_profiles.update(u.rstrip('/') for u in found if len(u) > 2 and u not in ('p', 'reel', 'stories', 'explore', 'accounts', 'direct', 'about', 'legal', 'privacy', 'terms', 'directory'))
            if 'unusual traffic' in text.lower() or 'captcha' in text.lower():
                captcha += 1
            else:
                captcha = max(0, captcha - 1)
        except:
            pass
        time.sleep(random.uniform(8.0, 15.0))
    return all_emails, all_profiles

def scrape_ig(page, username):
    try:
        page.goto(f'https://www.instagram.com/{username}/', wait_until='domcontentloaded', timeout=20000)
        page.wait_for_timeout(4000)
        html = page.content()
        text = ''
        try:
            text = page.locator('body').inner_text(timeout=3000)
        except:
            pass
        raw = re.findall(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', html + ' ' + text, re.I)
        valid = list(set(e.lower() for e in raw if is_valid_email(e)))
        bio = ' '.join(text.split())[:300] if text else ''
        return valid[0] if valid else '', bio, valid
    except:
        return '', '', []

def main():
    existing_path = '/mnt/c/Project Web3/scraping-data-email/outputs/v2_combined_1000.csv'
    output_path = '/mnt/c/Project Web3/scraping-data-email/outputs/v2_instagram_100.csv'
    target_new = 100

    existing_emails = set()
    existing_users = set()
    if Path(existing_path).exists():
        with open(existing_path, 'r', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                e = (row.get('Email') or '').strip().lower()
                u = (row.get('Username') or '').strip().lower()
                if e and is_valid_email(e): existing_emails.add(e)
                if u: existing_users.add(u)
    print(f'Existing: {len(existing_emails)} emails, {len(existing_users)} users', flush=True)

    # Diverse queries for Instagram
    brave_queries = [
        'site:instagram.com "@gmail.com" ugc creator email',
        'site:instagram.com "@gmail.com" brand deals collab',
        'site:instagram.com "@gmail.com" influencer sponsorship',
        'site:instagram.com "@gmail.com" beauty fashion lifestyle',
        'site:instagram.com "@gmail.com" travel food fitness',
        'site:instagram.com "@gmail.com" tech gaming crypto',
        'site:instagram.com "@gmail.com" mom parent family',
        'site:instagram.com "@gmail.com" dance music art photography',
        'site:instagram.com "@gmail.com" skincare makeup hair nails',
        'site:instagram.com "@gmail.com" fitness coach trainer gym',
        'site:instagram.com "@gmail.com" food blogger recipe chef',
        'site:instagram.com "@gmail.com" travel blogger vlogger adventure',
        'site:instagram.com "@gmail.com" photographer videographer filmmaker',
        'site:instagram.com "@gmail.com" graphic designer artist illustrator',
        'site:instagram.com "@gmail.com" music producer DJ singer songwriter',
        'site:instagram.com "@gmail.com" real estate agent property house',
        'site:instagram.com "@gmail.com" lawyer attorney legal law',
        'site:instagram.com "@gmail.com" doctor nurse health wellness',
        'site:instagram.com "@gmail.com" business entrepreneur startup',
        'site:instagram.com "@gmail.com" marketing agency social media',
        'site:instagram.com "@gmail.com" content creator collab partnership',
        'site:instagram.com "@gmail.com" comedy humor skit funny',
        'site:instagram.com "@gmail.com" yoga meditation mindfulness',
        'site:instagram.com "@gmail.com" car automotive motorcycle',
        'site:instagram.com "@gmail.com" finance investing money stock',
        'site:instagram.com "@gmail.com" education teacher tutor',
        'site:instagram.com "@gmail.com" pet animal dog cat',
        'site:instagram.com "@gmail.com" home decor interior design DIY',
        'site:instagram.com "@gmail.com" wedding event planner party',
        'site:instagram.com "@gmail.com" sustainable eco vegan plant',
        'site:instagram.com "@gmail.com" mental health self care',
        'site:instagram.com "@gmail.com" book review author writing',
        'site:instagram.com "@gmail.com" podcast host interview',
        'site:instagram.com "@gmail.com" golf tennis sports athlete',
        'site:instagram.com "@gmail.com" vintage thrift resale fashion',
        'site:instagram.com "@outlook.com" ugc creator influencer',
        'site:instagram.com "@outlook.com" brand deals collab email',
        'site:instagram.com "@yahoo.com" ugc creator influencer',
        'site:instagram.com "@yahoo.com" brand deals collab email',
        'site:instagram.com "@hotmail.com" creator influencer collab',
    ]

    google_queries = [
        'site:instagram.com "@gmail.com" ugc creator email contact',
        'site:instagram.com "@gmail.com" brand deals sponsorship collab',
        'site:instagram.com "@gmail.com" influencer beauty fashion',
        'site:instagram.com "@gmail.com" travel food fitness creator',
        'site:instagram.com "@gmail.com" tech gaming crypto creator',
        'site:instagram.com "@gmail.com" mom parent family creator',
        'site:instagram.com "@gmail.com" music art photography creator',
        'site:instagram.com "@gmail.com" skincare makeup hair creator',
        'site:instagram.com "@gmail.com" business entrepreneur marketing',
        'site:instagram.com "@gmail.com" content creator collab open',
    ]

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=True,
            args=['--disable-blink-features=AutomationControlled', '--no-sandbox']
        )

        # Phase 1: Brave
        print(f'\n=== Phase 1: Brave Search ({len(brave_queries)} queries) ===', flush=True)
        ctx = browser.new_context(
            viewport={'width': 1920, 'height': 1080}, locale='en-US',
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
        )
        page = ctx.new_page()
        page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')
        brave_emails, brave_profiles = brave_multi(page, brave_queries)
        ctx.close()
        print(f'Brave: {len(brave_emails)} emails, {len(brave_profiles)} profiles', flush=True)

        # Phase 2: Google
        print(f'\n=== Phase 2: Google Search ({len(google_queries)} queries) ===', flush=True)
        ctx = browser.new_context(
            viewport={'width': 1920, 'height': 1080}, locale='en-US',
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36',
        )
        page = ctx.new_page()
        page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')
        google_emails, google_profiles = google_multi(page, google_queries)
        ctx.close()
        print(f'Google: {len(google_emails)} emails, {len(google_profiles)} profiles', flush=True)

        all_emails = brave_emails | google_emails
        all_profiles = (brave_profiles | google_profiles) - existing_users
        new_emails = all_emails - existing_emails
        print(f'\nCombined: {len(new_emails)} new emails from search, {len(all_profiles)} new profiles', flush=True)

        # Save search emails
        with open('/mnt/c/Project Web3/scraping-data-email/outputs/instagram_search_emails.csv', 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Email', 'Source'])
            for e in sorted(new_emails):
                writer.writerow([e, 'instagram_search'])

        # Phase 3: Visit Instagram profiles
        profiles_list = sorted(all_profiles)[:300]
        print(f'\n=== Phase 3: Visiting {len(profiles_list)} Instagram profiles ===', flush=True)

        fieldnames = ['Username', 'Email', 'Phone_WhatsApp', 'Bio', 'Platform_Source',
                       'Profile_URL', 'Post_URL', 'Source_Topic', 'Relevance_Status']

        ctx = browser.new_context(
            viewport={'width': 1920, 'height': 1080}, locale='en-US',
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
        )
        page = ctx.new_page()
        page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

        emails_found = len(existing_emails)
        consecutive_empty = 0

        with open(output_path, 'w', newline='', encoding='utf-8') as dst:
            writer = csv.DictWriter(dst, fieldnames=fieldnames)
            writer.writeheader()

            for i, username in enumerate(profiles_list):
                if emails_found >= len(existing_emails) + target_new:
                    print(f'\nTarget reached: {emails_found - len(existing_emails)} new emails!')
                    break

                if consecutive_empty >= 25:
                    print(f'\n  [25 empty, pausing 60s]')
                    time.sleep(60)
                    consecutive_empty = 0
                    ctx.close()
                    ctx = browser.new_context(
                        viewport={'width': 1920, 'height': 1080}, locale='en-US',
                        user_agent=random.choice([
                            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
                            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36',
                        ]),
                    )
                    page = ctx.new_page()
                    page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

                email, bio, all_e = scrape_ig(page, username)
                if email:
                    emails_found += 1
                    consecutive_empty = 0
                else:
                    consecutive_empty += 1

                writer.writerow({
                    'Username': username, 'Email': email, 'Phone_WhatsApp': '',
                    'Bio': bio[:300], 'Platform_Source': 'instagram',
                    'Profile_URL': f'https://www.instagram.com/{username}/',
                    'Post_URL': '', 'Source_Topic': 'instagram_search',
                    'Relevance_Status': 'unreviewed',
                })
                dst.flush()

                m = f'e={email}' if email else '-'
                new_count = emails_found - len(existing_emails)
                print(f'  {i+1}/{len(profiles_list)} @{username}: {m} [{new_count}/{target_new}]', flush=True)
                time.sleep(random.uniform(2.0, 4.0))

        print(f'\n=== Done ===')
        print(f'New emails: {emails_found - len(existing_emails)}')
        print(f'Total: {emails_found}')
        print(f'Output: {output_path}')
        browser.close()

if __name__ == '__main__':
    main()
