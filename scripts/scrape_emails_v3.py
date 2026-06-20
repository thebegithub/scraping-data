import argparse
import csv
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


def is_valid_email(email):
    email = email.strip().lower()
    if not EMAIL_RE.match(email):
        return False
    if email in FAKE_EMAILS:
        return False
    if 'example.com' in email or 'domain.com' in email:
        return False
    local, domain = email.split('@', 1)
    if len(local) < 3 or len(domain) < 4:
        return False
    return True


def extract_email_from_html(html, text):
    all_content = html + ' ' + text
    raw_emails = re.findall(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', all_content, re.I)
    valid = list(set(e.lower() for e in raw_emails if is_valid_email(e)))
    return valid


def scrape_tiktok_profile(page, username):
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

        status_code = resp.status if resp else 0
        emails = extract_email_from_html(html, text)

        # Extract external links
        ext_links = re.findall(r'href="(https?://[^"]+)"', html)
        external = [l for l in ext_links if not any(b in l for b in
                    ('tiktok.com', 'tiktokcdn', 'byteoversea', 'google', 'gstatic', 'facebook', 'apple'))]

        bio = ' '.join(text.split())[:500] if text else ''

        return {
            'email': emails[0] if emails else '',
            'all_emails': emails,
            'bio': bio,
            'external_links': external[:5],
            'has_content': len(text) > 50,
            'status': status_code,
        }
    except Exception as e:
        return {
            'email': '',
            'all_emails': [],
            'bio': '',
            'external_links': [],
            'has_content': False,
            'status': 0,
        }


def collect_profiles_from_google(page, queries, max_pages=5):
    all_profiles = set()
    for qi, q in enumerate(queries):
        for pg in range(max_pages):
            try:
                start = pg * 10
                url = f'https://www.google.com/search?q={q.replace(" ", "+")}&start={start}&num=10'
                page.goto(url, wait_until='domcontentloaded', timeout=15000)
                page.wait_for_timeout(2500)
                html = page.content()
                text = ''
                try:
                    text = page.locator('body').inner_text(timeout=3000)
                except:
                    pass
                profiles = re.findall(r'tiktok\.com/@([A-Za-z0-9._-]+)', html + text)
                new = set(p for p in profiles if len(p) > 2)
                all_profiles.update(new)
                sys.stdout.write(f'\r  Q{qi+1}/{len(queries)} p{pg+1}: +{len(new)} = {len(all_profiles)} total')
                sys.stdout.flush()
            except:
                pass
            time.sleep(1.5)
    print()
    return sorted(all_profiles)


def generate_extended_queries():
    niches = [
        'ugc creator', 'influencer', 'brand deals', 'collab', 'sponsorship',
        'beauty', 'fashion', 'lifestyle', 'travel', 'food', 'fitness',
        'tech', 'gaming', 'crypto', 'mom', 'parent', 'dance', 'music',
        'art', 'photography', 'product review', 'unboxing', 'skincare',
        'makeup', 'hair', 'nails', 'pets', 'dogs', 'cats',
        'motivation', 'business', 'entrepreneur', 'marketing',
        'micro influencer', 'nano influencer', 'content creator',
    ]
    email_providers = ['@gmail.com', 'outlook.com', 'yahoo.com']
    actions = ['email', 'contact', 'collab', 'dm', 'business']

    queries = []
    for niche in niches:
        for prov in email_providers:
            queries.append(f'site:tiktok.com "{prov}" "{niche}"')
        for action in actions:
            queries.append(f'site:tiktok.com "@gmail.com" "{niche}" "{action}"')

    return queries


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--target", type=int, default=100)
    parser.add_argument("--max-profiles", type=int, default=1000)
    parser.add_argument("--delay", type=float, default=1.5)
    parser.add_argument("--resume", type=str, default="", help="Existing CSV to resume from")
    args = parser.parse_args()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = ['Username', 'Email', 'Phone_WhatsApp', 'Bio', 'Platform_Source',
                   'Profile_URL', 'Post_URL', 'Source_Topic', 'Relevance_Status',
                   'External_Links', 'All_Emails']

    existing_users = set()
    existing_emails = 0

    if args.resume and Path(args.resume).exists():
        with open(args.resume, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                u = row.get('Username', '').lower()
                if u:
                    existing_users.add(u)
                if row.get('Email'):
                    existing_emails += 1
        print(f'Resuming from {args.resume}: {len(existing_users)} users, {existing_emails} emails')

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=True,
            args=['--disable-blink-features=AutomationControlled', '--no-sandbox']
        )
        context = browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            locale='en-US',
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36',
        )
        page = context.new_page()
        page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

        queries = generate_extended_queries()
        print(f'=== Collecting profiles from Google ({len(queries)} queries) ===')
        profiles = collect_profiles_from_google(page, queries, max_pages=3)
        profiles = [p for p in profiles if p.lower() not in existing_users]
        profiles = profiles[:args.max_profiles]
        print(f'New profiles to check: {len(profiles)} (skipping {len(existing_users)} existing)')

        emails_found = existing_emails
        total_checked = 0

        with output_path.open('a' if existing_users else 'w', encoding='utf-8', newline='') as dst:
            writer = csv.DictWriter(dst, fieldnames=fieldnames)
            if not existing_users:
                writer.writeheader()

            print(f'\n=== Extracting emails (target: {args.target}, current: {emails_found}) ===')
            consecutive_empty = 0
            for i, username in enumerate(profiles):
                if emails_found >= args.target:
                    print(f'\nTarget reached: {emails_found} emails!')
                    break

                if consecutive_empty >= 15:
                    print(f'\n15 consecutive empty profiles, taking a break...')
                    time.sleep(10)
                    consecutive_empty = 0

                result = scrape_tiktok_profile(page, username)
                total_checked += 1
                email = result['email']

                if email:
                    emails_found += 1
                    consecutive_empty = 0
                else:
                    consecutive_empty += 1

                row = {
                    'Username': username,
                    'Email': email,
                    'Phone_WhatsApp': '',
                    'Bio': result['bio'][:300],
                    'Platform_Source': 'tiktok',
                    'Profile_URL': f'https://www.tiktok.com/@{username}',
                    'Post_URL': '',
                    'Source_Topic': 'google_search',
                    'Relevance_Status': 'unreviewed',
                    'External_Links': ' | '.join(result['external_links']),
                    'All_Emails': ' | '.join(result['all_emails']),
                }
                writer.writerow(row)
                dst.flush()

                marker = f'email={email}' if email else '-'
                print(f'  {i+1}/{len(profiles)} @{username}: {marker} [{emails_found}/{args.target}]', flush=True)
                time.sleep(args.delay)

        print(f'\n=== Done ===')
        print(f'Profiles checked: {total_checked}')
        print(f'Total emails found: {emails_found}')
        print(f'Output: {output_path}')

        browser.close()


if __name__ == '__main__':
    main()
