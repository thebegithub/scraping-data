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

        found = re.findall(r'tiktok\.com/@([A-Za-z0-9._-]+)', html)
        profiles.update(u for u in found if len(u) > 2)
    except:
        pass
    return emails, profiles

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
        bio = ' '.join(text.split())[:300] if text else ''
        return valid[0] if valid else '', bio, valid
    except:
        return '', '', []

def main():
    existing_path = '/mnt/c/Project Web3/scraping-data-email/outputs/v2_master_500_clean.csv'
    output_path = '/mnt/c/Project Web3/scraping-data-email/outputs/v2_batch2_500.csv'
    log_path = '/mnt/c/Project Web3/scraping-data-email/outputs/batch2_brave_log.txt'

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
        'podcast', 'book review', 'cooking', 'baking', 'chef',
        'home decor', 'interior design', 'DIY', 'craft',
        'sustainable', 'eco', 'vegan', 'plant based',
        'mental health', 'self care', 'meditation',
        'parenting', 'baby', 'toddler', 'family',
        'golf', 'tennis', 'running', 'hiking',
        'vintage', 'thrift', 'resale', 'fashion tips',
        'car', 'motorcycle', 'automotive',
        'finance', 'investing', 'stock', 'crypto trading',
        'education', 'teacher', 'learning',
        'comedy', 'humor', 'skit', 'funny',
        'music producer', 'DJ', 'singer', 'songwriter',
    ]
    providers = ['gmail.com', 'outlook.com', 'yahoo.com']

    for niche in niches:
        for prov in providers:
            queries.append(f'site:tiktok.com "@{prov}" "{niche}" email contact')
        queries.append(f'site:tiktok.com "@gmail.com" "{niche}" lets collab work')
        queries.append(f'site:tiktok.com "@gmail.com" "{niche}" dm email open')

    random.shuffle(queries)
    queries = queries[:300]

    all_brave_emails = set()
    all_profiles = set()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=True,
            args=['--disable-blink-features=AutomationControlled', '--no-sandbox']
        )

        print(f'\n=== Phase 1: Brave Search ({len(queries)} queries) ===', flush=True)
        for qi, q in enumerate(queries):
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
            new_e = [e for e in emails if e not in existing_emails and e not in all_brave_emails]
            all_brave_emails.update(emails)
            new_p = [p for p in profiles if p.lower() not in existing_users]
            all_profiles.update(new_p)
            ctx.close()

            sys.stdout.write(f'\r  Q{qi+1}/{len(queries)}: +{len(new_e)} emails ({len(all_brave_emails)}), +{len(new_p)} profiles ({len(all_profiles)})')
            sys.stdout.flush()
            time.sleep(random.uniform(2.0, 4.0))

            if (qi + 1) % 50 == 0:
                print(f'\n  --- Checkpoint: {len(all_brave_emails)} emails from search, {len(all_profiles)} profiles ---', flush=True)

        print(f'\n\nBrave search done: {len(all_brave_emails)} emails, {len(all_profiles)} profiles')

        # Phase 2: Visit TikTok profiles
        profiles_list = [p for p in sorted(all_profiles) if p.lower() not in existing_users]
        print(f'\n=== Phase 2: Visiting {len(profiles_list)} TikTok profiles ===', flush=True)

        fieldnames = ['Username', 'Email', 'Phone_WhatsApp', 'Bio', 'Platform_Source',
                       'Profile_URL', 'Post_URL', 'Source_Topic', 'Relevance_Status',
                       'External_Links', 'All_Emails']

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
                if emails_found >= 1064:
                    print(f'\nTarget reached: {emails_found} emails!')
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

                email, bio, all_emails = scrape_profile(page, username)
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
                    'Source_Topic': 'brave_search',
                    'Relevance_Status': 'unreviewed',
                    'External_Links': '',
                    'All_Emails': ' | '.join(all_emails),
                })
                dst.flush()

                m = f'e={email}' if email else '-'
                print(f'  {i+1}/{len(profiles_list)} @{username}: {m} [{emails_found}/1064]', flush=True)
                time.sleep(random.uniform(1.5, 3.0))

        # Save brave search emails too
        with open('/mnt/c/Project Web3/scraping-data-email/outputs/brave_emails_batch2.csv', 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Email', 'Source'])
            for e in sorted(all_brave_emails):
                if e not in existing_emails:
                    writer.writerow([e, 'brave_search'])

        print(f'\n=== Done ===')
        print(f'Total emails: {emails_found}')
        print(f'Output: {output_path}')
        browser.close()

if __name__ == '__main__':
    main()
