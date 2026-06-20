import argparse
import csv
import re
import sys
import time
from pathlib import Path
from urllib.parse import quote_plus

from playwright.sync_api import sync_playwright


FAKE_EMAILS = {
    'example@example.com',
    'email@example.com',
    'test@test.com',
    'your@email.com',
    'name@domain.com',
    'user@example.com',
}

EMAIL_RE = re.compile(r'^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$', re.I)


def is_valid_email(email):
    email = email.strip().lower()
    if not EMAIL_RE.match(email):
        return False
    if email in FAKE_EMAILS:
        return False
    if 'example.com' in email or 'domain.com' in email:
        return False
    if email.startswith('u002f@') or '.rig' in email:
        return False
    local, domain = email.split('@', 1)
    if len(local) < 3:
        return False
    if len(domain) < 4:
        return False
    return True


def collect_profiles_from_google(page, queries, max_pages=5):
    all_profiles = set()
    for q in queries:
        for pg in range(max_pages):
            try:
                start = pg * 10
                url = f'https://www.google.com/search?q={quote_plus(q)}&start={start}&num=10'
                page.goto(url, wait_until='domcontentloaded', timeout=15000)
                page.wait_for_timeout(2000)
                html = page.content()
                text = ''
                try:
                    text = page.locator('body').inner_text(timeout=3000)
                except:
                    pass
                profiles = re.findall(r'tiktok\.com/@([A-Za-z0-9._-]+)', html + text)
                all_profiles.update(profiles)
                sys.stdout.write(f'\r  Query {queries.index(q)+1}/{len(queries)} page {pg+1}: {len(all_profiles)} total profiles')
                sys.stdout.flush()
            except Exception as e:
                pass
            time.sleep(1)
    print()
    return sorted(all_profiles)


def extract_email_from_profile(page, username):
    try:
        url = f'https://www.tiktok.com/@{username}'
        page.goto(url, wait_until='domcontentloaded', timeout=20000)
        page.wait_for_timeout(4000)

        html = page.content()
        text = ''
        try:
            text = page.locator('body').inner_text(timeout=3000)
        except:
            pass

        combined = html + ' ' + text

        all_emails = re.findall(r'[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}', combined, re.I)
        mailto = re.findall(r'mailto:([A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,})', html, re.I)
        all_emails.extend(mailto)

        valid = list(set(e.lower() for e in all_emails if is_valid_email(e)))

        ext_links = re.findall(r'href="(https?://[^"]+)"', html)
        external = [l for l in ext_links if not any(b in l for b in ('tiktok.com', 'tiktokcdn', 'byteoversea', 'google', 'gstatic'))]

        bio = ' '.join(text.split())[:500] if text else ''

        return {
            'email': valid[0] if valid else '',
            'all_emails': valid,
            'bio': bio,
            'external_links': external[:5],
            'has_content': len(text) > 100,
        }
    except Exception as e:
        return {
            'email': '',
            'all_emails': [],
            'bio': f'ERROR: {e}',
            'external_links': [],
            'has_content': False,
        }


def main():
    parser = argparse.ArgumentParser(description="Scrape TikTok emails via Google search + profile enrichment")
    parser.add_argument("--output", required=True, help="Output CSV path.")
    parser.add_argument("--target", type=int, default=100, help="Target number of emails to find.")
    parser.add_argument("--max-profiles", type=int, default=500, help="Max profiles to check.")
    parser.add_argument("--delay", type=float, default=2.0, help="Delay between profile visits.")
    args = parser.parse_args()

    queries = [
        'site:tiktok.com "@gmail.com" "collab" OR "contact" OR "email"',
        'site:tiktok.com "@gmail.com" "creator" OR "ugc" OR "influencer"',
        'site:tiktok.com "@gmail.com" "brand deals" OR "partnership"',
        'site:tiktok.com "@gmail.com" "sponsorship" OR "business"',
        'site:tiktok.com "@gmail.com" "fashion" OR "lifestyle" OR "beauty"',
        'site:tiktok.com "@gmail.com" "travel" OR "food" OR "fitness"',
        'site:tiktok.com "outlook.com" OR "yahoo.com" "creator" OR "ugc"',
        'site:tiktok.com "@gmail.com" "micro influencer"',
        'site:tiktok.com "@gmail.com" "tech" OR "gaming" OR "crypto"',
        'site:tiktok.com "@gmail.com" "music" OR "art" OR "dance"',
        'site:tiktok.com "@gmail.com" "mom" OR "parent" OR "family"',
        'site:tiktok.com "@gmail.com" "product review" OR "unboxing"',
    ]

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=True,
            args=['--disable-blink-features=AutomationControlled', '--no-sandbox']
        )
        context = browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            locale='en-US',
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
        )
        page = context.new_page()
        page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

        print(f'=== Collecting profiles from Google ({len(queries)} queries, 5 pages each) ===')
        profiles = collect_profiles_from_google(page, queries, max_pages=5)
        profiles = profiles[:args.max_profiles]
        print(f'Total unique profiles to check: {len(profiles)}')

        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        fieldnames = ['Username', 'Email', 'Phone_WhatsApp', 'Bio', 'Platform_Source',
                       'Profile_URL', 'Post_URL', 'Source_Topic', 'Relevance_Status',
                       'External_Links', 'All_Emails']

        seen_users = set()
        emails_found = 0
        rows = []

        with output_path.open('w', encoding='utf-8', newline='') as dst:
            writer = csv.DictWriter(dst, fieldnames=fieldnames)
            writer.writeheader()

            print(f'\n=== Extracting emails (target: {args.target} emails) ===')
            for i, username in enumerate(profiles):
                if emails_found >= args.target:
                    print(f'\nTarget reached: {emails_found} emails found!')
                    break
                if username.lower() in seen_users:
                    continue
                seen_users.add(username.lower())

                result = extract_email_from_profile(page, username)
                email = result['email']

                if email:
                    emails_found += 1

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
                rows.append(row)
                writer.writerow(row)
                dst.flush()

                status = f'email={email}' if email else '-'
                print(f'  {i+1}/{len(profiles)} @{username}: {status} [{emails_found} emails found]', flush=True)
                time.sleep(args.delay)

        print(f'\n=== Done ===')
        print(f'Profiles checked: {len(rows)}')
        print(f'Emails found: {emails_found}')
        print(f'Output: {output_path}')

        browser.close()

    return emails_found


if __name__ == '__main__':
    main()
