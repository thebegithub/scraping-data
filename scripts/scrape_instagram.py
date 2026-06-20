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

def brave_search(page, query):
    profiles = set()
    emails = set()
    try:
        url = f'https://search.brave.com/search?q={query.replace(" ", "+")}&source=web'
        page.goto(url, wait_until='domcontentloaded', timeout=20000)
        page.wait_for_timeout(3000)
        text = page.locator('body').inner_text(timeout=5000)
        html = page.content()
        raw = re.findall(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', text + ' ' + html, re.I)
        for e in raw:
            if is_valid_email(e):
                emails.add(e.lower())
        found = re.findall(r'instagram\.com/([A-Za-z0-9._]+)', html)
        profiles.update(u.rstrip('/') for u in found if len(u) > 2 and u not in ('p', 'reel', 'stories', 'explore', 'accounts', 'direct', 'about', 'legal', 'privacy', 'terms', 'directory'))
    except:
        pass
    return emails, profiles

def google_search(page, query):
    profiles = set()
    emails = set()
    try:
        url = f'https://www.google.com/search?q={query.replace(" ", "+")}&num=10&hl=en&gl=us'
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
                emails.add(e.lower())
        found = re.findall(r'instagram\.com/([A-Za-z0-9._]+)', html + text)
        profiles.update(u.rstrip('/') for u in found if len(u) > 2 and u not in ('p', 'reel', 'stories', 'explore', 'accounts', 'direct', 'about', 'legal', 'privacy', 'terms', 'directory'))
        if 'unusual traffic' in text.lower() or 'captcha' in text.lower():
            return emails, profiles, 'captcha'
    except:
        pass
    return emails, profiles, 'ok'

def scrape_instagram_profile(page, username):
    try:
        url = f'https://www.instagram.com/{username}/'
        page.goto(url, wait_until='domcontentloaded', timeout=20000)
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

    niches = [
        'ugc creator', 'influencer', 'brand deals', 'collab', 'sponsorship',
        'beauty', 'fashion', 'lifestyle', 'travel', 'food', 'fitness',
        'tech', 'gaming', 'crypto', 'mom', 'parent', 'dance', 'music',
        'art', 'photography', 'product review', 'unboxing', 'skincare',
        'makeup', 'hair', 'nails', 'pets', 'dogs', 'cats',
        'motivation', 'business', 'entrepreneur', 'marketing',
        'micro influencer', 'nano influencer', 'content creator',
        'wedding', 'event planner', 'real estate', 'yoga',
        'podcast', 'book review', 'cooking', 'baking', 'chef',
        'home decor', 'interior design', 'DIY', 'craft',
        'sustainable', 'eco', 'vegan', 'plant based',
        'mental health', 'self care', 'meditation',
        'parenting', 'baby', 'toddler', 'family',
        'car', 'motorcycle', 'automotive',
        'finance', 'investing', 'stock',
        'education', 'teacher', 'learning',
        'comedy', 'humor', 'skit',
    ]
    providers = ['gmail.com', 'outlook.com', 'yahoo.com']

    ig_queries = []
    for niche in niches:
        for prov in providers[:2]:
            ig_queries.append(f'site:instagram.com "@{prov}" "{niche}" email contact')
        ig_queries.append(f'site:instagram.com "@gmail.com" "{niche}" lets collab')
        ig_queries.append(f'site:instagram.com "@gmail.com" "{niche}" dm email')

    random.shuffle(ig_queries)
    ig_queries = ig_queries[:250]

    all_ig_emails = set()
    all_ig_profiles = set()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=True,
            args=['--disable-blink-features=AutomationControlled', '--no-sandbox']
        )

        # Phase 1a: Brave Search for Instagram
        print(f'\n=== Phase 1a: Brave Search for Instagram ({len(ig_queries)} queries) ===', flush=True)
        for qi, q in enumerate(ig_queries):
            ctx = browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                locale='en-US',
                user_agent=random.choice([
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
                    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36',
                ]),
            )
            page = ctx.new_page()
            page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

            emails, profiles = brave_search(page, q)
            new_e = [e for e in emails if e not in existing_emails and e not in all_ig_emails]
            all_ig_emails.update(emails)
            new_p = [p for p in profiles if p.lower() not in existing_users]
            all_ig_profiles.update(new_p)
            ctx.close()

            sys.stdout.write(f'\r  Q{qi+1}/{len(ig_queries)}: +{len(new_e)} emails ({len(all_ig_emails)}), +{len(new_p)} profiles ({len(all_ig_profiles)})')
            sys.stdout.flush()
            time.sleep(random.uniform(2.0, 4.0))

            if (qi + 1) % 50 == 0:
                print(f'\n  --- Checkpoint: {len(all_ig_emails)} emails, {len(all_ig_profiles)} profiles ---', flush=True)

        print(f'\n\nBrave done: {len(all_ig_emails)} emails, {len(all_ig_profiles)} profiles')

        # Phase 1b: Google Search for Instagram
        print(f'\n=== Phase 1b: Google Search for Instagram ===', flush=True)
        google_queries = [
            'site:instagram.com "@gmail.com" ugc creator email',
            'site:instagram.com "@gmail.com" brand deals collab',
            'site:instagram.com "@gmail.com" influencer sponsorship',
            'site:instagram.com "@gmail.com" beauty fashion lifestyle',
            'site:instagram.com "@gmail.com" travel food fitness',
            'site:instagram.com "@gmail.com" tech gaming crypto',
            'site:instagram.com "@gmail.com" mom parent family',
            'site:instagram.com "@gmail.com" dance music art',
            'site:instagram.com "@gmail.com" skincare makeup hair',
            'site:instagram.com "@gmail.com" fitness coach trainer',
            'site:instagram.com "@gmail.com" food blogger recipe',
            'site:instagram.com "@gmail.com" travel blogger vlogger',
            'site:instagram.com "@gmail.com" photographer designer',
            'site:instagram.com "@gmail.com" music producer DJ',
            'site:instagram.com "@gmail.com" real estate property',
            'site:instagram.com "@gmail.com" lawyer attorney',
            'site:instagram.com "@gmail.com" doctor nurse health',
            'site:instagram.com "@gmail.com" business entrepreneur',
            'site:instagram.com "@gmail.com" marketing agency',
            'site:instagram.com "@gmail.com" content creator collab',
        ]
        captcha_count = 0
        for qi, q in enumerate(google_queries):
            if captcha_count >= 3:
                print(f'\n  Too many CAPTCHAs on Google, skipping')
                break
            ctx = browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                locale='en-US',
                user_agent=random.choice([
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
                    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36',
                ]),
            )
            page = ctx.new_page()
            page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')
            emails, profiles, status = google_search(page, q)
            new_e = [e for e in emails if e not in existing_emails and e not in all_ig_emails]
            all_ig_emails.update(emails)
            new_p = [p for p in profiles if p.lower() not in existing_users]
            all_ig_profiles.update(new_p)
            ctx.close()
            if status == 'captcha':
                captcha_count += 1
            else:
                captcha_count = max(0, captcha_count - 1)
            sys.stdout.write(f'\r  GQ{qi+1}/{len(google_queries)}: +{len(new_e)} emails ({len(all_ig_emails)})')
            sys.stdout.flush()
            time.sleep(random.uniform(8.0, 15.0))

        print(f'\n\nAfter search: {len(all_ig_emails)} emails, {len(all_ig_profiles)} profiles')

        # Phase 2: Visit Instagram profiles
        profiles_list = [p for p in sorted(all_ig_profiles) if p.lower() not in existing_users]
        print(f'\n=== Phase 2: Visiting {len(profiles_list)} Instagram profiles ===', flush=True)

        fieldnames = ['Username', 'Email', 'Phone_WhatsApp', 'Bio', 'Platform_Source',
                       'Profile_URL', 'Post_URL', 'Source_Topic', 'Relevance_Status']

        ctx = browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            locale='en-US',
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
                    print(f'\n  [25 empty, pausing 60s + rotating context]')
                    time.sleep(60)
                    consecutive_empty = 0
                    ctx.close()
                    ctx = browser.new_context(
                        viewport={'width': 1920, 'height': 1080},
                        locale='en-US',
                        user_agent=random.choice([
                            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
                            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36',
                        ]),
                    )
                    page = ctx.new_page()
                    page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

                email, bio, all_emails = scrape_instagram_profile(page, username)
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
                    'Platform_Source': 'instagram',
                    'Profile_URL': f'https://www.instagram.com/{username}/',
                    'Post_URL': '',
                    'Source_Topic': 'instagram_search',
                    'Relevance_Status': 'unreviewed',
                })
                dst.flush()

                m = f'e={email}' if email else '-'
                new_count = emails_found - len(existing_emails)
                print(f'  {i+1}/{len(profiles_list)} @{username}: {m} [{new_count}/{target_new}]', flush=True)
                time.sleep(random.uniform(2.0, 4.0))

        # Save all search emails
        with open('/mnt/c/Project Web3/scraping-data-email/outputs/instagram_search_emails.csv', 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Email', 'Source'])
            for e in sorted(all_ig_emails):
                if e not in existing_emails:
                    writer.writerow([e, 'instagram_search'])

        print(f'\n=== Done ===')
        print(f'New emails: {emails_found - len(existing_emails)}')
        print(f'Total: {emails_found}')
        print(f'Output: {output_path}')
        browser.close()

if __name__ == '__main__':
    main()
