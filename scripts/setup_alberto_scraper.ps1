$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$VendorDir = Join-Path $ProjectRoot "vendor"
$RepoDir = Join-Path $VendorDir "instagram-tiktok-scraper"

New-Item -ItemType Directory -Force -Path $VendorDir | Out-Null

if (Test-Path $RepoDir) {
    Write-Host "Repository already exists: $RepoDir"
    Write-Host "To update it manually, run: git pull"
    exit 0
}

git clone https://github.com/AlbertoQuian/instagram-tiktok-scraper.git $RepoDir

Write-Host ""
Write-Host "Cloned to: $RepoDir"
Write-Host "Next:"
Write-Host "  cd `"$RepoDir`""
Write-Host "  python -m venv venv"
Write-Host "  .\venv\Scripts\Activate.ps1"
Write-Host "  pip install -r requirements.txt"
Write-Host "  playwright install chromium"
Write-Host "  python run_web.py"

