import csv
import re
import time
import sys
import random
from pathlib import Path

try:
    import requests
except ImportError:
    print("pip install requests beautifulsoup4")
    sys.exit(1)

FAKE = {'u002f@', 'example.com', 'domain.com', 'test.com', 'test@gmail.com'}
EMAIL_RE = re.compile(r'^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$', re.I)

HEADERS_LIST = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36',
    'Mozilla/5.0 (X11; Linux x86_54) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:136.0) Gecko/20100101 Firefox/136.0',
]

def is_valid_email(e):
    e = e.strip().lower()
    if not EMAIL_RE.match(e):
        return False
    if any(p in e for p in FAKE):
        return False
    local, domain = e.split('@', 1)
    return len(local) >= 3 and len(domain) >= 4

def search_bing(query, session):
    """Search Bing and extract TikTok usernames + emails"""
    profiles = set()
    emails = set()
    try:
        url = f'https://www.bing.com/search?q={query.replace(" ", "+")}&count=50'
        headers = {'User-Agent': random.choice(HEADERS_LIST)}
        resp = session.get(url, headers=headers, timeout=15)
        text = resp.text

        found_users = re.findall(r'tiktok\.com/@([A-Za-z0-9._-]+)', text)
        profiles.update(u for u in found_users if len(u) > 2)

        found_emails = re.findall(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', text, re.I)
        emails.update(e.lower() for e in found_emails if is_valid_email(e))
    except Exception as ex:
        print(f'  Bing error: {ex}')
    return profiles, emails

def search_duckduckgo(query, session):
    """Search DuckDuckGo HTML version"""
    profiles = set()
    emails = set()
    try:
        url = f'https://html.duckduckgo.com/html/?q={query.replace(" ", "+")}'
        headers = {'User-Agent': random.choice(HEADERS_LIST)}
        resp = session.get(url, headers=headers, timeout=15)
        text = resp.text

        found_users = re.findall(r'tiktok\.com/@([A-Za-z0-9._-]+)', text)
        profiles.update(u for u in found_users if len(u) > 2)

        found_emails = re.findall(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', text, re.I)
        emails.update(e.lower() for e in found_emails if is_valid_email(e))
    except Exception as ex:
        print(f'  DDG error: {ex}')
    return profiles, emails

def search_startpage(query, session):
    """Search Startpage"""
    profiles = set()
    emails = set()
    try:
        url = f'https://www.startpage.com/do/search?q={query.replace(" ", "+")}'
        headers = {'User-Agent': random.choice(HEADERS_LIST)}
        resp = session.get(url, headers=headers, timeout=15)
        text = resp.text

        found_users = re.findall(r'tiktok\.com/@([A-Za-z0-9._-]+)', text)
        profiles.update(u for u in found_users if len(u) > 2)

        found_emails = re.findall(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', text, re.I)
        emails.update(e.lower() for e in found_emails if is_valid_email(e))
    except Exception as ex:
        print(f'  Startpage error: {ex}')
    return profiles, emails

def main():
    existing_emails = set()
    existing_users = set()
    unified_path = 'all_emails_unified.csv'

    if Path(unified_path).exists():
        with open(unified_path) as f:
            for line in f:
                e = line.strip().lower()
                if e and '@' in e and is_valid_email(e):
                    existing_emails.add(e)
    print(f'Existing emails: {len(existing_emails)}')

    queries = [
        'site:tiktok.com "@gmail.com" ugc creator email',
        'site:tiktok.com "@gmail.com" collab brand deals',
        'site:tiktok.com "@gmail.com" influencer partnership',
        'site:tiktok.com "@gmail.com" sponsorship business',
        'site:tiktok.com "@gmail.com" beauty fashion lifestyle',
        'site:tiktok.com "@gmail.com" travel food fitness',
        'site:tiktok.com "@gmail.com" tech gaming crypto',
        'site:tiktok.com "@gmail.com" mom parent family',
        'site:tiktok.com "@gmail.com" dance music art',
        'site:tiktok.com "@gmail.com" product review unboxing',
        'site:tiktok.com "@gmail.com" skincare makeup hair',
        'site:tiktok.com "@gmail.com" photography creative',
        'site:tiktok.com "@gmail.com" motivation business',
        'site:tiktok.com "@gmail.com" micro influencer',
        'site:tiktok.com "outlook.com" ugc creator collab',
        'site:tiktok.com "yahoo.com" ugc creator collab',
        'site:tiktok.com "@gmail.com" work with me collab',
        'site:tiktok.com "@gmail.com" pets dogs cats',
        'site:tiktok.com "@gmail.com" fitness gym workout',
        'site:tiktok.com "@gmail.com" food recipe cooking',
        'site:tiktok.com "@gmail.com" travel vlog adventure',
        'site:tiktok.com "@gmail.com" style outfit ootd',
        'site:tiktok.com "@gmail.com" home decor design',
        'site:tiktok.com "@gmail.com" finance money investing',
        'site:tiktok.com "@gmail.com" education learning',
        'site:tiktok.com "@gmail.com" comedy humor skit',
        'site:tiktok.com "@gmail.com" music singer songwriter',
        'site:tiktok.com "@gmail.com" yoga meditation',
        'site:tiktok.com "@gmail.com" car automotive',
        'site:tiktok.com "@gmail.com" sports basketball',
        'site:tiktok.com "@gmail.com" book review author',
        'site:tiktok.com "@gmail.com" podcast interview',
        'site:tiktok.com "@gmail.com" wedding event planner',
        'site:tiktok.com "@gmail.com" nail art salon',
        'site:tiktok.com "@gmail.com" barber hairdresser',
        'tiktok.com bio "@gmail.com" email contact collab',
        'tiktok.com bio "outlook.com" email collab',
        'tiktok.com profile "@gmail.com" business inquiry',
        'tiktok creator email "@gmail.com" open collab',
        'tiktok influencer "@gmail.com" brand deal contact',
    ]

    all_profiles = set()
    all_new_emails = set()
    session = requests.Session()

    print(f'\n=== Phase 1: Search ({len(queries)} queries) ===')
    for qi, q in enumerate(queries):
        profiles_b, emails_b = search_bing(q, session)
        profiles_d, emails_d = search_duckduckgo(q, session)
        profiles_s, emails_s = search_startpage(q, session)

        new_profiles = (profiles_b | profiles_d | profiles_s) - all_profiles - existing_users
        new_emails = (emails_b | emails_d | emails_s) - existing_emails - all_new_emails
        all_profiles.update(new_profiles)
        all_new_emails.update(new_emails)

        print(f'  Q{qi+1}/{len(queries)}: +{len(new_emails)} emails ({len(all_new_emails)} total), +{len(new_profiles)} profiles ({len(all_profiles)} total)', flush=True)
        time.sleep(random.uniform(2, 4))

    print(f'\n=== Phase 1 Complete: {len(all_new_emails)} new emails, {len(all_profiles)} profiles ===')

    output_path = 'outputs/scraping_requests_batch.csv'
    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Email', 'Source'])
        for e in sorted(all_new_emails):
            writer.writerow([e, 'search_engines'])

    all_emails = existing_emails | all_new_emails
    with open(unified_path, 'w') as f:
        for e in sorted(all_emails):
            f.write(e + '\n')

    print(f'\n=== DONE ===')
    print(f'New emails found: {len(all_new_emails)}')
    print(f'Total emails: {len(all_emails)}')
    print(f'Output: {output_path}')

if __name__ == '__main__':
    main()
