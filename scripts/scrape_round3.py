import csv, random, re, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

csv.field_size_limit(10**7)
FAKE = {'u002f@', 'example.com', 'domain.com', 'test.com', '.watch', '.read'}
EMAIL_RE = re.compile(r'^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$', re.I)

def valid(e):
    e = e.strip().lower()
    if not EMAIL_RE.match(e): return False
    if any(p in e for p in FAKE): return False
    local, domain = e.split('@', 1)
    return len(local) >= 3 and len(domain) >= 4

def brave_search(page, q):
    emails, profiles = set(), set()
    try:
        page.goto(f'https://search.brave.com/search?q={q.replace(" ", "+")}&source=web', wait_until='domcontentloaded', timeout=20000)
        page.wait_for_timeout(3000)
        text = page.locator('body').inner_text(timeout=5000)
        html = page.content()
        for e in re.findall(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', text+' '+html, re.I):
            if valid(e): emails.add(e.lower())
        for u in re.findall(r'tiktok\.com/@([A-Za-z0-9._-]+)', html):
            if len(u) > 2: profiles.add(('tiktok', u))
        for u in re.findall(r'instagram\.com/([A-Za-z0-9._]+)', html):
            if len(u) > 2 and u not in ('p','reel','stories','explore','accounts','direct','about','legal','privacy','terms','directory'):
                profiles.add(('instagram', u))
    except: pass
    return emails, profiles

def google_search(page, q):
    emails, profiles = set(), set()
    try:
        page.goto(f'https://www.google.com/search?q={q.replace(" ", "+")}&num=10&hl=en&gl=us', wait_until='domcontentloaded', timeout=15000)
        page.wait_for_timeout(random.uniform(2500, 4000)/1000)
        html = page.content()
        text = ''
        try: text = page.locator('body').inner_text(timeout=3000)
        except: pass
        for e in re.findall(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', html+' '+text, re.I):
            if valid(e): emails.add(e.lower())
        for u in re.findall(r'tiktok\.com/@([A-Za-z0-9._-]+)', html+text):
            if len(u) > 2: profiles.add(('tiktok', u))
        for u in re.findall(r'instagram\.com/([A-Za-z0-9._]+)', html+text):
            if len(u) > 2 and u not in ('p','reel','stories','explore','accounts','direct','about','legal','privacy','terms','directory'):
                profiles.add(('instagram', u))
        if 'unusual traffic' in text.lower() or 'captcha' in text.lower():
            return emails, profiles, 'captcha'
    except: pass
    return emails, profiles, 'ok'

def scrape_tiktok(page, username):
    try:
        page.goto(f'https://www.tiktok.com/@{username}', wait_until='domcontentloaded', timeout=20000)
        page.wait_for_timeout(4000)
        html = page.content()
        text = ''
        try: text = page.locator('body').inner_text(timeout=3000)
        except: pass
        raw = re.findall(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', html+' '+text, re.I)
        valid_e = list(set(e.lower() for e in raw if valid(e)))
        bio = ' '.join(text.split())[:300] if text else ''
        return valid_e[0] if valid_e else '', bio, valid_e
    except: return '', '', []

def scrape_instagram(page, username):
    try:
        page.goto(f'https://www.instagram.com/{username}/', wait_until='domcontentloaded', timeout=20000)
        page.wait_for_timeout(4000)
        html = page.content()
        text = ''
        try: text = page.locator('body').inner_text(timeout=3000)
        except: pass
        raw = re.findall(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', html+' '+text, re.I)
        valid_e = list(set(e.lower() for e in raw if valid(e)))
        bio = ' '.join(text.split())[:300] if text else ''
        return valid_e[0] if valid_e else '', bio, valid_e
    except: return '', '', []

def main():
    existing_path = '/mnt/c/Project Web3/scraping-data-email/all_emails_unified.csv'
    output_path = '/mnt/c/Project Web3/scraping-data-email/outputs/v2_scrape_500_new.csv'
    target_new = 500

    existing_emails = set()
    existing_users = set()
    if Path(existing_path).exists():
        with open(existing_path, 'r', encoding='utf-8') as f:
            for line in f:
                e = line.strip().lower()
                if valid(e): existing_emails.add(e)
    # Also load from outputs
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

    # Queries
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
        'lawyer', 'doctor', 'nurse', 'therapist',
        'barber', 'hairstylist', 'nail tech',
        'tattoo', 'piercing',
        'golf', 'tennis', 'running', 'hiking',
        'vintage', 'thrift', 'resale',
    ]
    providers = ['gmail.com', 'outlook.com', 'yahoo.com']
    platforms = ['tiktok', 'instagram']

    brave_qs = []
    google_qs = []
    for niche in niches:
        for prov in providers[:2]:
            for plat in platforms:
                brave_qs.append(f'site:{plat}.com "@{prov}" "{niche}" email contact')
                google_qs.append(f'site:{plat}.com "@{prov}" "{niche}" email collab')
        for plat in platforms:
            brave_qs.append(f'site:{plat}.com "@gmail.com" "{niche}" lets collab')
            google_qs.append(f'site:{plat}.com "@gmail.com" "{niche}" dm email')

    random.shuffle(brave_qs)
    random.shuffle(google_qs)
    brave_qs = brave_qs[:100]
    google_qs = google_qs[:60]

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=['--disable-blink-features=AutomationControlled', '--no-sandbox'])

        # Phase 1: Brave Search
        print(f'\n=== Phase 1: Brave ({len(brave_qs)} queries) ===', flush=True)
        all_search_emails = set()
        all_profiles = set()
        for qi, q in enumerate(brave_qs):
            ctx = browser.new_context(viewport={'width': 1920, 'height': 1080}, locale='en-US',
                user_agent=random.choice([
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
                    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36',
                ]))
            page = ctx.new_page()
            page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')
            emails, profiles = brave_search(page, q)
            new_e = [e for e in emails if e not in existing_emails and e not in all_search_emails]
            all_search_emails.update(emails)
            for plat, u in profiles:
                if u.lower() not in existing_users:
                    all_profiles.add((plat, u))
            ctx.close()
            sys.stdout.write(f'\r  BQ{qi+1}/{len(brave_qs)}: +{len(new_e)} = {len(all_search_emails)} emails, {len(all_profiles)} profiles')
            sys.stdout.flush()
            time.sleep(random.uniform(2.0, 4.0))
        print(f'\nBrave done: {len(all_search_emails)} emails, {len(all_profiles)} profiles', flush=True)

        # Phase 2: Google Search
        print(f'\n=== Phase 2: Google ({len(google_qs)} queries) ===', flush=True)
        captcha = 0
        for qi, q in enumerate(google_qs):
            if captcha >= 3:
                print(f'\n  Too many CAPTCHAs, skipping Google')
                break
            ctx = browser.new_context(viewport={'width': 1920, 'height': 1080}, locale='en-US',
                user_agent=random.choice([
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
                    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36',
                ]))
            page = ctx.new_page()
            page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')
            emails, profiles, status = google_search(page, q)
            new_e = [e for e in emails if e not in existing_emails and e not in all_search_emails]
            all_search_emails.update(emails)
            for plat, u in profiles:
                if u.lower() not in existing_users:
                    all_profiles.add((plat, u))
            ctx.close()
            if status == 'captcha': captcha += 1
            else: captcha = max(0, captcha - 1)
            sys.stdout.write(f'\r  GQ{qi+1}/{len(google_qs)}: +{len(new_e)} = {len(all_search_emails)} emails, {len(all_profiles)} profiles')
            sys.stdout.flush()
            time.sleep(random.uniform(8.0, 15.0))
        print(f'\nGoogle done: {len(all_search_emails)} emails, {len(all_profiles)} profiles', flush=True)

        new_search_emails = all_search_emails - existing_emails
        print(f'\nTotal baru dari search: {len(new_search_emails)} emails', flush=True)

        # Phase 3: Visit profiles
        profiles_list = sorted(all_profiles)[:500]
        print(f'\n=== Phase 3: Visit {len(profiles_list)} profiles ===', flush=True)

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

            for i, (plat, username) in enumerate(profiles_list):
                if emails_found >= len(existing_emails) + target_new:
                    print(f'\nTarget reached: {emails_found - len(existing_emails)} new emails!')
                    break

                if consecutive_empty >= 25:
                    print(f'\n  [25 empty, pausing 60s]')
                    time.sleep(60)
                    consecutive_empty = 0
                    ctx.close()
                    ctx = browser.new_context(viewport={'width': 1920, 'height': 1080}, locale='en-US',
                        user_agent=random.choice([
                            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
                            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36',
                        ]))
                    page = ctx.new_page()
                    page.add_init_script('Object.defineProperty(navigator, "webdriver", { get: () => undefined })')

                if plat == 'instagram':
                    email, bio, all_e = scrape_instagram(page, username)
                    profile_url = f'https://www.instagram.com/{username}/'
                else:
                    email, bio, all_e = scrape_tiktok(page, username)
                    profile_url = f'https://www.tiktok.com/@username'

                if email:
                    emails_found += 1
                    consecutive_empty = 0
                else:
                    consecutive_empty += 1

                writer.writerow({
                    'Username': username, 'Email': email, 'Phone_WhatsApp': '',
                    'Bio': bio[:300], 'Platform_Source': plat,
                    'Profile_URL': profile_url, 'Post_URL': '',
                    'Source_Topic': f'{plat}_search', 'Relevance_Status': 'unreviewed',
                })
                dst.flush()

                m = f'e={email}' if email else '-'
                new_count = emails_found - len(existing_emails)
                print(f'  {i+1}/{len(profiles_list)} @{username} ({plat}): {m} [{new_count}/{target_new}]', flush=True)
                time.sleep(random.uniform(2.0, 4.0))

        # Save search emails
        with open('/mnt/c/Project Web3/scraping-data-email/outputs/search_emails_round3.csv', 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Email', 'Source'])
            for e in sorted(new_search_emails):
                writer.writerow([e, 'search_round3'])

        print(f'\n=== Done ===')
        print(f'New from profiles: {emails_found - len(existing_emails)}')
        print(f'New from search: {len(new_search_emails)}')
        print(f'Output: {output_path}')
        browser.close()

if __name__ == '__main__':
    main()
