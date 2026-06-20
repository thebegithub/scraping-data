import re
import csv
import time
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

FAKE = {'u002f@', 'example.com', 'domain.com', 'test.com'}
EMAIL_RE = re.compile(r'^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$', re.I)

def is_valid_email(e):
    e = e.strip().lower()
    if not EMAIL_RE.match(e): return False
    if any(p in e for p in FAKE): return False
    local, domain = e.split('@', 1)
    return len(local) >= 3 and len(domain) >= 4

def extract_emails_from_brave(page, query):
    """Search Brave and extract emails + usernames from results"""
    url = f'https://search.brave.com/search?q={query.replace(" ", "+")}&source=web'
    try:
        page.goto(url, wait_until='domcontentloaded', timeout=20000)
        page.wait_for_timeout(3000)
        text = page.locator('body').inner_text(timeout=5000)

        # Extract emails
        raw_emails = re.findall(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', text, re.I)
        valid_emails = list(set(e.lower() for e in raw_emails if is_valid_email(e)))

        # Extract TikTok usernames from results
        html = page.content()
        usernames = re.findall(r'tiktok\.com/@([A-Za-z0-9._-]+)', html)
        usernames = list(set(u for u in usernames if len(u) > 2))

        # Also try to match username:email patterns
        pairs = re.findall(r'@([A-Za-z0-9._-]+).*?([a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,})', text, re.I)
        for u, e in pairs:
            if is_valid_email(e) and e.lower() not in valid_emails:
                valid_emails.append(e.lower())

        return valid_emails, usernames
    except Exception as ex:
        print(f'  Error: {ex}')
        return [], []

def scrape_profile(page, username):
    """Visit TikTok profile and extract email from SSR HTML"""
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
    existing_path = 'outputs/all_scraped_clean.csv'
    output_path = 'outputs/brave_1k.csv'

    # Load existing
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

    all_brave_emails = set()
    all_profiles = set()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=True,
            args=['--disable-blink-features=AutomationControlled', '--no-sandbox']
        )

        print(f'=== Phase 1: Brave Search ({len(queries)} queries) ===')
        for qi, q in enumerate(queries):
            ctx = browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                locale='en-US',
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
            )
            page = ctx.new_page()
            page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

            emails, usernames = extract_emails_from_brave(page, q)
            new_emails = len([e for e in emails if e not in existing_emails and e not in all_brave_emails])
            all_brave_emails.update(emails)
            all_profiles.update(u for u in usernames if u.lower() not in existing_users)
            ctx.close()

            print(f'  Q{qi+1}/{len(queries)}: +{new_emails} emails, +{len(usernames)} profiles = {len(all_brave_emails)} total emails', flush=True)
            time.sleep(2)

        # Phase 2: Visit TikTok profiles for more emails
        profiles_to_check = [p for p in sorted(all_profiles) if p.lower() not in existing_users]
        print(f'\n=== Phase 2: Visiting {len(profiles_to_check)} TikTok profiles ===')

        ctx = browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            locale='en-US',
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
        )
        page = ctx.new_page()
        page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

        profile_emails = 0
        empty_streak = 0
        with open(output_path, 'w', newline='', encoding='utf-8') as dst:
            writer = csv.writer(dst)
            writer.writerow(['Username', 'Email', 'Source'])
            for u in profiles_to_check:
                if len(existing_emails) + profile_emails >= target:
                    break
                if empty_streak >= 20:
                    time.sleep(30)
                    empty_streak = 0

                email = scrape_profile(page, u)
                if email and email not in existing_emails and email not in all_brave_emails:
                    all_brave_emails.add(email)
                    profile_emails += 1
                    empty_streak = 0
                else:
                    empty_streak += 1

                writer.writerow([u, email, 'tiktok_profile'])
                dst.flush()
                m = f'e={email}' if email else '-'
                print(f'  @{u}: {m} [{len(existing_emails)+profile_emails}/{target}]', flush=True)
                time.sleep(1.5)

        browser.close()

    total = len(existing_emails) + profile_emails
    print(f'\n=== DONE: {total} total emails ({len(existing_emails)} existing + {profile_emails} new from Brave) ===')

    # Write all new Brave emails to separate file
    with open('outputs/brave_search_all_emails.csv', 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['Email', 'Source'])
        for e in sorted(all_brave_emails):
            if e not in existing_emails:
                writer.writerow([e, 'brave_search'])

if __name__ == '__main__':
    main()
