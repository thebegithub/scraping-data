import csv
import re
import time
import sys
import random
import urllib.parse
import urllib.request
from pathlib import Path

EMAIL_RE = re.compile(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', re.I)
FAKE = {'u002f@', 'example.com', 'domain.com', 'test.com', 'email@example', 'user@domain'}

def is_valid(e):
    e = e.strip().lower()
    if not re.match(r'^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$', e): return False
    if any(p in e for p in FAKE): return False
    local, domain = e.split('@', 1)
    return len(local) >= 3 and len(domain) >= 4

def search_brave(query, retries=3):
    encoded = urllib.parse.quote(query)
    url = f'https://search.brave.com/search?q={encoded}'
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'identity',
            })
            with urllib.request.urlopen(req, timeout=20) as resp:
                return resp.read().decode('utf-8', errors='ignore')
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = 30 * (attempt + 1) + random.uniform(5, 15)
                print(f'    Rate limited, waiting {wait:.0f}s...', flush=True)
                time.sleep(wait)
            else:
                print(f'    HTTP {e.code}')
                return ''
        except Exception as ex:
            print(f'    Error: {ex}')
            return ''
    return ''

def extract_emails(text):
    raw = EMAIL_RE.findall(text)
    return set(e.lower() for e in raw if is_valid(e))

def extract_profiles(text):
    found = re.findall(r'tiktok\.com/@([A-Za-z0-9._-]+)', text)
    return set(u for u in found if len(u) > 2)

def main():
    existing_emails = set()
    unified_path = 'all_emails_unified.csv'
    if Path(unified_path).exists():
        with open(unified_path) as f:
            for line in f:
                e = line.strip().lower()
                if is_valid(e):
                    existing_emails.add(e)
    print(f'Existing: {len(existing_emails)} emails')

    queries = [
        'site:tiktok.com "@gmail.com" ugc creator email collab',
        'site:tiktok.com "@gmail.com" brand deals sponsorship creator',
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
        'site:tiktok.com "outlook.com" ugc creator collab',
        'site:tiktok.com "yahoo.com" ugc creator collab',
        'site:tiktok.com "@gmail.com" lets collab work together',
        'site:tiktok.com "@gmail.com" fitness gym workout health',
        'site:tiktok.com "@gmail.com" food recipe cooking chef',
        'site:tiktok.com "@gmail.com" travel vlog adventure',
        'site:tiktok.com "@gmail.com" finance money investing',
        'site:tiktok.com "@gmail.com" comedy humor skit content',
        'site:tiktok.com "@gmail.com" yoga meditation wellness',
        'site:tiktok.com "@gmail.com" car automotive motorcycle',
        'site:tiktok.com "@gmail.com" sports basketball football',
        'site:tiktok.com "@gmail.com" podcast interview host',
        'site:tiktok.com "@gmail.com" wedding event planner',
        'site:tiktok.com "@gmail.com" nail art salon beauty',
        'site:tiktok.com "@gmail.com" barber hairdresser stylist',
        'site:tiktok.com "@gmail.com" real estate agent property',
        'site:tiktok.com "@gmail.com" lawyer attorney legal',
        'site:tiktok.com "@gmail.com" doctor nurse health',
        'site:tiktok.com "@gmail.com" therapist counselor coach',
        'site:tiktok.com "@gmail.com" vegan plant based',
        'site:tiktok.com "@gmail.com" sustainable eco friendly',
        'site:tiktok.com "@gmail.com" vintage thrift resale',
        'site:tiktok.com "@hotmail.com" creator collab email',
        'site:tiktok.com "@outlook.com" creator collab email',
        'site:tiktok.com "@gmail.com" open for collab brand',
        'site:tiktok.com "@gmail.com" dm email contact collab',
        'site:tiktok.com "@gmail.com" business inquiry collab',
        'site:tiktok.com "@gmail.com" content creator contact',
    ]

    random.shuffle(queries)

    all_new_emails = set()
    all_profiles = set()

    print(f'\n=== Brave Search ({len(queries)} queries) ===')
    for qi, q in enumerate(queries):
        html = search_brave(q, retries=3)
        if not html:
            continue

        emails = extract_emails(html)
        profiles = extract_profiles(html)
        new_e = emails - existing_emails - all_new_emails
        new_p = profiles - all_profiles
        all_new_emails.update(new_e)
        all_profiles.update(new_p)

        print(f'  Q{qi+1}/{len(queries)}: +{len(new_e)}e +{len(new_p)}p = {len(all_new_emails)}e {len(all_profiles)}p', flush=True)
        time.sleep(random.uniform(8, 15))

    output_path = 'outputs/brave_search_new_emails.csv'
    with open(output_path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['Email', 'Source'])
        for e in sorted(all_new_emails):
            writer.writerow([e, 'brave_search'])

    existing_emails.update(all_new_emails)
    with open(unified_path, 'w') as f:
        for e in sorted(existing_emails):
            f.write(e + '\n')

    profiles_path = 'outputs/brave_discovered_profiles.csv'
    with open(profiles_path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['Username', 'Source'])
        for u in sorted(all_profiles):
            writer.writerow([u, 'brave_search'])

    print(f'\n=== DONE ===')
    print(f'New emails: {len(all_new_emails)}')
    print(f'New profiles: {len(all_profiles)}')
    print(f'Total emails: {len(existing_emails)}')

if __name__ == '__main__':
    main()
