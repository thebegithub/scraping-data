import csv
import sys
from pathlib import Path

csv.field_size_limit(10**7)

EMAIL_RE = __import__('re').compile(r'^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$', __import__('re').I)
FAKE = {'example.com', 'domain.com', 'test.com', 'u002f@'}

def valid(e):
    e = (e or '').strip().lower()
    if not EMAIL_RE.match(e): return False
    if any(f in e for f in FAKE): return False
    local, domain = e.split('@', 1)
    return len(local) >= 3 and len(domain) >= 4

output_dir = Path('/mnt/c/Project Web3/scraping-data-email/outputs')
seen_emails = set()
seen_users = set()
rows = []

for csv_file in sorted(output_dir.glob('*.csv')):
    try:
        with open(csv_file, 'r', encoding='utf-8', errors='ignore') as f:
            reader = csv.DictReader(f)
            for row in reader:
                email = (row.get('Email') or '').strip().lower()
                username = (row.get('Username') or '').strip().lower()
                
                if not valid(email):
                    continue
                if email in seen_emails:
                    continue
                if username and username in seen_users:
                    continue
                
                seen_emails.add(email)
                if username:
                    seen_users.add(username)
                
                rows.append({
                    'Username': row.get('Username', ''),
                    'Email': email,
                    'Phone_WhatsApp': row.get('Phone_WhatsApp', ''),
                    'Bio': (row.get('Bio') or '')[:300],
                    'Platform_Source': row.get('Platform_Source', 'tiktok'),
                    'Profile_URL': row.get('Profile_URL', ''),
                    'Post_URL': row.get('Post_URL', ''),
                    'Source_Topic': row.get('Source_Topic', 'multi_source'),
                    'Relevance_Status': 'unreviewed',
                })
    except Exception as e:
        pass

out = output_dir / 'v2_master_500.csv'
with open(out, 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=['Username', 'Email', 'Phone_WhatsApp', 'Bio',
                                            'Platform_Source', 'Profile_URL', 'Post_URL',
                                            'Source_Topic', 'Relevance_Status'])
    writer.writeheader()
    writer.writerows(rows)

print(f'Unique emails merged: {len(rows)}')
print(f'Output: {out}')
