# Retropick TikTok Pilot Runbook

## Phase 0 - Decision

Start with TikTok only.

Do not try to reach 1M records yet. The first target is a quality sample:

- 20-50 seed creators.
- 20-50 posts per creator.
- 500-2,000 rows.
- Manual review of relevance before scaling.

## Phase 1 - Scraper Setup

Run:

```powershell
.\scripts\setup_alberto_scraper.ps1
```

This creates:

```text
vendor\instagram-tiktok-scraper
```

Then:

```powershell
cd .\vendor\instagram-tiktok-scraper
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install chromium
python run_web.py
```

Open:

```text
http://127.0.0.1:5000
```

Use `config/seed_profiles.csv` as the first set of TikTok accounts to add.

Recommended first run settings:

- Platform: TikTok
- Max posts per profile: 30
- Download media: off
- Screenshots: off
- Export CSV: on

CLI alternative:

```powershell
python main.py --platform tiktok --max-posts 30 --no-media --no-screenshots
```

## Phase 2 - Raw CSV Placement

After the scraper exports CSV, copy it here:

```text
raw_leads\alberto_dataset.csv
```

Expected raw fields vary by scraper version. The local normalizer handles common names such as:

- username
- account
- author
- platform
- caption
- description
- text
- post_url
- url
- profile_url
- hashtags

## Phase 3 - Normalize

Run:

```powershell
python .\scripts\normalize_alberto_export.py --input .\raw_leads\alberto_dataset.csv --output .\raw_leads\tiktok_public_leads.csv
```

This outputs:

```csv
Username,Email,Phone_WhatsApp,Bio,Platform_Source,Profile_URL,Post_URL,Source_Topic,Relevance_Status
```

## Phase 4 - Merge

Run:

```powershell
python .\scripts\merge_leads.py --input-dir .\raw_leads --output .\outputs\master_leads.csv
```

The merger:

- Scans all CSV files in `raw_leads`.
- Maps different header names into one schema.
- Extracts public emails and Indonesian/international phone-like strings from public text.
- Normalizes Indonesian phone numbers to `+62`.
- Deduplicates by email first, then username plus platform.

## Phase 5 - Review

Open:

```text
outputs\master_leads.csv
```

Add manual review status:

- `relevant`
- `maybe`
- `irrelevant`
- `do_not_contact`

Only move reviewed, relevant rows into outreach tooling.

## Scaling Rule

Scale only after the pilot sample is useful.

Suggested gate:

- 30%+ rows are relevant creators.
- 10%+ have an official external link or public business contact.
- Manual review finds no obvious junk source dominating the CSV.

