import csv, random, re, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

csv.field_size_limit(10**7)
FAKE = {'u002f@', 'example.com', 'domain.com', 'test.com', '.watch', '.read', 'email@', 'your@', 'name@', 'user@'}
EMAIL_RE = re.compile(r'^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$', re.I)

def valid(e):
    e = e.strip().lower()
    if not EMAIL_RE.match(e): return False
    if any(p in e for p in FAKE): return False
    local, domain = e.split('@', 1)
    if len(local) < 3 or len(domain) < 4: return False
    if domain in ('example.com', 'domain.com', 'test.com'): return False
    return True

def extract_emails(text, html=''):
    raw = re.findall(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', text + ' ' + html, re.I)
    return list(set(e.lower() for e in raw if valid(e)))

def brave_search(page, q):
    emails, urls = set(), set()
    try:
        page.goto(f'https://search.brave.com/search?q={q.replace(" ", "+")}&source=web', wait_until='domcontentloaded', timeout=20000)
        page.wait_for_timeout(3000)
        text = page.locator('body').inner_text(timeout=5000)
        html = page.content()
        emails.update(extract_emails(text, html))
        # Extract linktree/beacons/about.me URLs
        for u in re.findall(r'https?://(?:linktr\.ee|beacons\.ai|about\.me|komi\.io|contactinbio\.com|stan\.store|bio\.link)/([A-Za-z0-9._-]+)', html):
            urls.add(('bio', u))
        # Extract YouTube channels
        for u in re.findall(r'youtube\.com/@([A-Za-z0-9._-]+)', html):
            urls.add(('youtube', u))
        # Extract Twitter/X
        for u in re.findall(r'(?:twitter|x)\.com/([A-Za-z0-9._-]+)', html):
            if u not in ('intent', 'share', 'search', 'home', 'explore', 'notifications', 'messages', 'settings'):
                urls.add(('twitter', u))
    except: pass
    return emails, urls

def google_search(page, q):
    emails, urls = set(), set()
    try:
        page.goto(f'https://www.google.com/search?q={q.replace(" ", "+")}&num=10&hl=en&gl=us', wait_until='domcontentloaded', timeout=15000)
        page.wait_for_timeout(random.uniform(2500, 4000)/1000)
        html = page.content()
        text = ''
        try: text = page.locator('body').inner_text(timeout=3000)
        except: pass
        emails.update(extract_emails(text, html))
        for u in re.findall(r'https?://(?:linktr\.ee|beacons\.ai|about\.me|komi\.io|stan\.store|bio\.link)/([A-Za-z0-9._-]+)', html):
            urls.add(('bio', u))
        for u in re.findall(r'youtube\.com/@([A-Za-z0-9._-]+)', html):
            urls.add(('youtube', u))
        for u in re.findall(r'(?:twitter|x)\.com/([A-Za-z0-9._-]+)', html):
            if u not in ('intent', 'share', 'search', 'home', 'explore', 'notifications', 'messages', 'settings'):
                urls.add(('twitter', u))
        if 'unusual traffic' in text.lower() or 'captcha' in text.lower():
            return emails, urls, 'captcha'
    except: pass
    return emails, urls, 'ok'

def scrape_bio_page(page, url):
    try:
        page.goto(url, wait_until='domcontentloaded', timeout=20000)
        page.wait_for_timeout(3000)
        text = page.locator('body').inner_text(timeout=5000)
        html = page.content()
        return extract_emails(text, html)
    except: return []

def scrape_youtube(page, channel):
    try:
        page.goto(f'https://www.youtube.com/@{channel}/about', wait_until='domcontentloaded', timeout=20000)
        page.wait_for_timeout(3000)
        text = page.locator('body').inner_text(timeout=5000)
        html = page.content()
        return extract_emails(text, html)
    except: return []

def scrape_twitter(page, handle):
    try:
        page.goto(f'https://x.com/{handle}', wait_until='domcontentloaded', timeout=20000)
        page.wait_for_timeout(4000)
        text = page.locator('body').inner_text(timeout=5000)
        html = page.content()
        return extract_emails(text, html)
    except: return []

def main():
    existing_path = '/mnt/c/Project Web3/scraping-data-email/all_emails_unified.csv'
    output_path = '/mnt/c/Project Web3/scraping-data-email/outputs/v2_scrape_extra.csv'
    target_new = 500

    existing_emails = set()
    existing_users = set()
    if Path(existing_path).exists():
        with open(existing_path, 'r', encoding='utf-8') as f:
            for line in f:
                e = line.strip().lower()
                if valid(e): existing_emails.add(e)
    for fp in Path('/mnt/c/Project Web3/scraping-data-email/outputs').glob('*.csv'):
        try:
            with open(fp, 'r', encoding='utf-8', errors='ignore') as fh:
                for row in csv.DictReader(fh):
                    e = (row.get('Email') or '').strip().lower()
                    u = (row.get('Username') or '').strip().lower()
                    if valid(e): existing_emails.add(e)
                    if u: existing_users.add(u)
        except: pass
    print(f'Existing: {len(existing_emails)} emails, {len(existing_users)} users', flush=True)

    # Strategy 1: Bio/Linktree/Beacons pages
    bio_queries = [
        'linktr.ee ugc creator email contact',
        'linktr.ee influencer collaboration email',
        'beacons.ai creator email contact collab',
        'about.me fashion blogger email',
        'about.me fitness influencer email',
        'about.me food blogger email',
        'about.me travel creator email',
        'komi.io creator email contact',
        'stan.store creator email',
        'bio.link content creator email',
        'linktr.ee beauty creator email',
        'linktr.ee tech reviewer email',
        'linktr.ee musician artist email',
        'linktr.ee photographer email',
        'linktr.ee business entrepreneur email',
        'beauty blogger email contact collaboration',
        'fitness coach email contact collaboration',
        'food blogger email contact collaboration',
        'travel blogger email contact collaboration',
        'tech reviewer email contact collaboration',
        'fashion influencer email contact collaboration',
        'mom blogger email contact collaboration',
        'pet influencer email contact collaboration',
        'gaming creator email contact collaboration',
        'music artist email contact collaboration',
    ]

    # Strategy 2: YouTube about pages
    youtube_queries = [
        'youtube ugc creator email about contact',
        'youtube beauty guru email contact',
        'youtube fitness creator email contact',
        'youtube tech reviewer email contact',
        'youtube gaming creator email contact',
        'youtube food creator email contact',
        'youtube travel creator email contact',
        'youtube music artist email contact',
        'youtube photography channel email contact',
        'youtube education creator email contact',
    ]

    # Strategy 3: Twitter/X bios
    twitter_queries = [
        'site:twitter.com ugc creator email collab',
        'site:x.com ugc creator email collab',
        'site:twitter.com influencer email contact',
        'site:x.com influencer email contact',
        'site:twitter.com beauty creator email',
        'site:x.com beauty creator email',
        'site:twitter.com fitness creator email',
        'site:x.com fitness creator email',
    ]

    # Strategy 4: Direct email search (no site: prefix)
    direct_queries = [
        'tiktok creator public email gmail contact collab',
        'instagram influencer public email gmail contact collab',
        'ugc creator email address contact collaboration',
        'influencer email address contact collaboration',
        'micro influencer email address contact',
        'nano influencer email address contact',
        'content creator email address contact brand',
        'beauty influencer email address contact',
        'fitness influencer email address contact',
        'food blogger email address contact',
        'travel blogger email address contact',
        'tech reviewer email address contact',
        'gaming creator email address contact',
        'mom blogger email address contact',
        'pet influencer email address contact',
        'fashion blogger email address contact',
        'music artist email address contact',
        'photographer email address contact',
        'podcast host email address contact',
        'youtube creator email address contact',
    ]

    all_bio_urls = set()
    all_youtube = set()
    all_twitter = set()
    all_search_emails = set()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=['--disable-blink-features=AutomationControlled', '--no-sandbox'])

        # Phase 1: Bio pages
        print(f'\n=== Phase 1: Bio Pages ({len(bio_queries)} queries) ===', flush=True)
        for qi, q in enumerate(bio_queries):
            ctx = browser.new_context(viewport={'width': 1920, 'height': 1080}, locale='en-US',
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36')
            page = ctx.new_page()
            page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')
            emails, urls = brave_search(page, q)
            new_e = [e for e in emails if e not in existing_emails and e not in all_search_emails]
            all_search_emails.update(emails)
            for typ, u in urls:
                if typ == 'bio': all_bio_urls.add(u)
            ctx.close()
            sys.stdout.write(f'\r  BQ{qi+1}/{len(bio_queries)}: +{len(new_e)} emails, {len(all_bio_urls)} bio URLs')
            sys.stdout.flush()
            time.sleep(random.uniform(2.0, 4.0))
        print(f'\nBio search done: {len(all_search_emails)} emails, {len(all_bio_urls)} bio URLs', flush=True)

        # Phase 2: YouTube
        print(f'\n=== Phase 2: YouTube ({len(youtube_queries)} queries) ===', flush=True)
        for qi, q in enumerate(youtube_queries):
            ctx = browser.new_context(viewport={'width': 1920, 'height': 1080}, locale='en-US',
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36')
            page = ctx.new_page()
            page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')
            result = google_search(page, q)
            emails, urls = result[0], result[1]
            new_e = [e for e in emails if e not in existing_emails and e not in all_search_emails]
            all_search_emails.update(emails)
            for typ, u in urls:
                if typ == 'youtube': all_youtube.add(u)
            ctx.close()
            sys.stdout.write(f'\r  YQ{qi+1}/{len(youtube_queries)}: +{len(new_e)} emails, {len(all_youtube)} YT channels')
            sys.stdout.flush()
            time.sleep(random.uniform(8.0, 15.0))
        print(f'\nYouTube done: {len(all_search_emails)} emails, {len(all_youtube)} channels', flush=True)

        # Phase 3: Twitter
        print(f'\n=== Phase 3: Twitter ({len(twitter_queries)} queries) ===', flush=True)
        for qi, q in enumerate(twitter_queries):
            ctx = browser.new_context(viewport={'width': 1920, 'height': 1080}, locale='en-US',
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36')
            page = ctx.new_page()
            page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')
            emails, urls = brave_search(page, q)
            new_e = [e for e in emails if e not in existing_emails and e not in all_search_emails]
            all_search_emails.update(emails)
            for typ, u in urls:
                if typ == 'twitter': all_twitter.add(u)
            ctx.close()
            sys.stdout.write(f'\r  TQ{qi+1}/{len(twitter_queries)}: +{len(new_e)} emails, {len(all_twitter)} Twitter')
            sys.stdout.flush()
            time.sleep(random.uniform(2.0, 4.0))
        print(f'\nTwitter done: {len(all_search_emails)} emails, {len(all_twitter)} Twitter', flush=True)

        # Phase 4: Direct search
        print(f'\n=== Phase 4: Direct Search ({len(direct_queries)} queries) ===', flush=True)
        captcha = 0
        for qi, q in enumerate(direct_queries):
            if captcha >= 3: break
            ctx = browser.new_context(viewport={'width': 1920, 'height': 1080}, locale='en-US',
                user_agent=random.choice([
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
                    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36',
                ]))
            page = ctx.new_page()
            page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')
            result = google_search(page, q)
            if len(result) == 3:
                emails, urls, status = result
                if status == 'captcha': captcha += 1
            else:
                emails, urls = result
            new_e = [e for e in emails if e not in existing_emails and e not in all_search_emails]
            all_search_emails.update(emails)
            ctx.close()
            sys.stdout.write(f'\r  DQ{qi+1}/{len(direct_queries)}: +{len(new_e)} emails = {len(all_search_emails)} total')
            sys.stdout.flush()
            time.sleep(random.uniform(8.0, 15.0))
        print(f'\nDirect done: {len(all_search_emails)} emails total', flush=True)

        new_search = all_search_emails - existing_emails
        print(f'\n=== Total baru dari search: {len(new_search)} emails ===', flush=True)

        # Phase 5: Visit bio pages
        bio_list = list(all_bio_urls)[:200]
        print(f'\n=== Phase 5: Visit {len(bio_list)} bio pages ===', flush=True)

        fieldnames = ['Username', 'Email', 'Phone_WhatsApp', 'Bio', 'Platform_Source',
                       'Profile_URL', 'Post_URL', 'Source_Topic', 'Relevance_Status']

        ctx = browser.new_context(viewport={'width': 1920, 'height': 1080}, locale='en-US',
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36')
        page = ctx.new_page()
        page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

        emails_found = len(existing_emails)
        consecutive_empty = 0

        with open(output_path, 'w', newline='', encoding='utf-8') as dst:
            writer = csv.DictWriter(dst, fieldnames=fieldnames)
            writer.writeheader()

            # Visit bio pages
            for i, username in enumerate(bio_list):
                if emails_found >= len(existing_emails) + target_new:
                    print(f'\nTarget reached: {emails_found - len(existing_emails)} new!')
                    break
                if consecutive_empty >= 20:
                    time.sleep(30)
                    consecutive_empty = 0
                    ctx.close()
                    ctx = browser.new_context(viewport={'width': 1920, 'height': 1080}, locale='en-US',
                        user_agent=random.choice([
                            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
                            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36',
                        ]))
                    page = ctx.new_page()
                    page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

                url = f'https://linktr.ee/{username}' if '/' not in username else f'https://{username}'
                page_emails = scrape_bio_page(page, url)
                if page_emails:
                    email = page_emails[0]
                    emails_found += 1
                    consecutive_empty = 0
                else:
                    email = ''
                    consecutive_empty += 1

                writer.writerow({
                    'Username': username, 'Email': email, 'Phone_WhatsApp': '',
                    'Bio': '', 'Platform_Source': 'linktree',
                    'Profile_URL': url, 'Post_URL': '',
                    'Source_Topic': 'bio_page', 'Relevance_Status': 'unreviewed',
                })
                dst.flush()
                m = f'e={email}' if email else '-'
                nc = emails_found - len(existing_emails)
                print(f'  Bio {i+1}/{len(bio_list)} @{username}: {m} [{nc}/{target_new}]', flush=True)
                time.sleep(random.uniform(2.0, 4.0))

            # Visit YouTube about pages
            yt_list = list(all_youtube)[:100]
            print(f'\n=== Visit {len(yt_list)} YouTube channels ===', flush=True)
            for i, channel in enumerate(yt_list):
                if emails_found >= len(existing_emails) + target_new:
                    print(f'\nTarget reached!')
                    break
                if consecutive_empty >= 20:
                    time.sleep(30)
                    consecutive_empty = 0
                    ctx.close()
                    ctx = browser.new_context(viewport={'width': 1920, 'height': 1080}, locale='en-US',
                        user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36')
                    page = ctx.new_page()
                    page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

                page_emails = scrape_youtube(page, channel)
                if page_emails:
                    email = page_emails[0]
                    emails_found += 1
                    consecutive_empty = 0
                else:
                    email = ''
                    consecutive_empty += 1

                writer.writerow({
                    'Username': channel, 'Email': email, 'Phone_WhatsApp': '',
                    'Bio': '', 'Platform_Source': 'youtube',
                    'Profile_URL': f'https://www.youtube.com/@{channel}',
                    'Post_URL': '', 'Source_Topic': 'youtube_about',
                    'Relevance_Status': 'unreviewed',
                })
                dst.flush()
                m = f'e={email}' if email else '-'
                nc = emails_found - len(existing_emails)
                print(f'  YT {i+1}/{len(yt_list)} @{channel}: {m} [{nc}/{target_new}]', flush=True)
                time.sleep(random.uniform(2.0, 4.0))

            # Visit Twitter profiles
            tw_list = list(all_twitter)[:100]
            print(f'\n=== Visit {len(tw_list)} Twitter profiles ===', flush=True)
            for i, handle in enumerate(tw_list):
                if emails_found >= len(existing_emails) + target_new:
                    print(f'\nTarget reached!')
                    break
                if consecutive_empty >= 20:
                    time.sleep(30)
                    consecutive_empty = 0
                    ctx.close()
                    ctx = browser.new_context(viewport={'width': 1920, 'height': 1080}, locale='en-US',
                        user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36')
                    page = ctx.new_page()
                    page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

                page_emails = scrape_twitter(page, handle)
                if page_emails:
                    email = page_emails[0]
                    emails_found += 1
                    consecutive_empty = 0
                else:
                    email = ''
                    consecutive_empty += 1

                writer.writerow({
                    'Username': handle, 'Email': email, 'Phone_WhatsApp': '',
                    'Bio': '', 'Platform_Source': 'twitter',
                    'Profile_URL': f'https://x.com/{handle}',
                    'Post_URL': '', 'Source_Topic': 'twitter_profile',
                    'Relevance_Status': 'unreviewed',
                })
                dst.flush()
                m = f'e={email}' if email else '-'
                nc = emails_found - len(existing_emails)
                print(f'  TW {i+1}/{len(tw_list)} @{handle}: {m} [{nc}/{target_new}]', flush=True)
                time.sleep(random.uniform(2.0, 4.0))

        # Save search emails
        with open('/mnt/c/Project Web3/scraping-data-email/outputs/search_emails_extra.csv', 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Email', 'Source'])
            for e in sorted(new_search):
                writer.writerow([e, 'extra_search'])

        print(f'\n=== DONE ===')
        print(f'New emails: {emails_found - len(existing_emails)}')
        print(f'Total: {emails_found}')
        print(f'Output: {output_path}')
        browser.close()

if __name__ == '__main__':
    main()
