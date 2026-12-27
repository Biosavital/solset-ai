# ================================================================
#  SOLSET-IR — COMPREHENSIVE STATUS REPORT
#  Run from anywhere — auto-detects project root
# ================================================================

$ErrorActionPreference = 'Continue'

# پیدا کردن مسیر پروژه
$root = "D:\solset-ir\source"
if (-not (Test-Path "$root\backend\manage.py")) {
    Write-Host "ERROR: Project not found at $root" -ForegroundColor Red
    exit
}

$reportFile = "$root\STATUS-REPORT.txt"
$c = New-Object System.Collections.ArrayList

function Add-Line($text) { [void]$c.Add($text) }
function Add-Header($title) {
    Add-Line ""
    Add-Line "================================================================"
    Add-Line "  $title"
    Add-Line "================================================================"
}
function Add-Sub($title) {
    Add-Line ""
    Add-Line "--- $title ---"
}

# ============================================================
#  METADATA
# ============================================================
Add-Header "SOLSET-IR — STATUS REPORT"
Add-Line "Generated: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
Add-Line "Root: $root"

# ============================================================
#  GIT
# ============================================================
Add-Header "GIT"

Set-Location $root

Add-Sub "Current branch"
Add-Line (git branch --show-current 2>&1 | Out-String).Trim()

Add-Sub "Last 20 commits"
Add-Line (git log --oneline -20 2>&1 | Out-String).Trim()

Add-Sub "Uncommitted changes"
$status = git status --short 2>&1
if ($status) {
    Add-Line ($status | Out-String).Trim()
} else {
    Add-Line "(clean working tree)"
}

Add-Sub "Ahead of origin"
Add-Line (git rev-list --count origin/main..HEAD 2>&1 | Out-String).Trim()

# ============================================================
#  BACKEND — ENVIRONMENT
# ============================================================
Add-Header "BACKEND — ENVIRONMENT"

Set-Location "$root\backend"

$venvPython = "$root\backend\.venv\Scripts\python.exe"

Add-Sub "Python"
Add-Line (& $venvPython --version 2>&1 | Out-String).Trim()

Add-Sub "Django version"
Add-Line (& $venvPython -m django --version 2>&1 | Out-String).Trim()

Add-Sub "Installed packages (top-level)"
$pipList = & $venvPython -m pip list 2>&1 | Select-String "Django|djangorestframework|spectacular|jwt|cors|whitenoise|decouple|gunicorn|psycopg|redis|celery|pillow|openpyxl|pandas"
if ($pipList) { Add-Line ($pipList | Out-String).Trim() }

# ============================================================
#  BACKEND — TESTS
# ============================================================
Add-Header "BACKEND — TESTS"

Add-Sub "Django check"
$checkOut = & $venvPython manage.py check 2>&1 | Out-String
Add-Line $checkOut.Trim()

Add-Sub "Tests (apps.crm.tests + core.test_invitations)"
$testOut = & $venvPython manage.py test apps.crm.tests core.test_invitations --verbosity=0 2>&1 | Out-String
Add-Line ($testOut -split "`n" | Select-Object -Last 8 | Out-String).Trim()

Add-Sub "All test files in project"
$testFiles = Get-ChildItem -Path "$root\backend" -Recurse -Include "test_*.py","tests*.py" -ErrorAction SilentlyContinue | Where-Object { $_.FullName -notmatch '\.venv|__pycache__' }
if ($testFiles) {
    $testFiles | ForEach-Object { Add-Line "  $($_.FullName.Replace($root,''))" }
} else {
    Add-Line "  (none found)"
}

# ============================================================
#  BACKEND — MIGRATIONS
# ============================================================
Add-Header "BACKEND — MIGRATIONS"

Add-Sub "Pending (not applied)"
$pending = & $venvPython manage.py showmigrations 2>&1 | Select-String "\[ \]"
if ($pending) {
    Add-Line ($pending | Out-String).Trim()
} else {
    Add-Line "(none — all applied)"
}

Add-Sub "Migration files by app"
$migDirs = Get-ChildItem -Path "$root\backend" -Recurse -Directory -Filter "migrations" -ErrorAction SilentlyContinue | Where-Object { $_.FullName -notmatch '\.venv|__pycache__' }
foreach ($d in $migDirs) {
    $app = $d.Parent.Name
    $files = Get-ChildItem -Path $d.FullName -Filter "*.py" -ErrorAction SilentlyContinue | Where-Object { $_.Name -ne "__init__.py" } | Sort-Object Name
    if ($files) {
        Add-Line "  $app ($($files.Count) migrations):"
        $files | ForEach-Object { Add-Line "    - $($_.Name)" }
    }
}

# ============================================================
#  BACKEND — APPS & MODELS
# ============================================================
Add-Header "BACKEND — APPS & MODELS"

$modelOut = & $venvPython manage.py shell -c "from django.apps import apps; [print(f'{a.label}: ' + ', '.join([m.__name__ for m in a.get_models()])) for a in apps.get_app_configs() if a.get_models()]" 2>&1 | Out-String
Add-Line $modelOut.Trim()

# ============================================================
#  BACKEND — URLS
# ============================================================
Add-Header "BACKEND — URLS"

$urlOut = & $venvPython manage.py shell -c "from django.urls import get_resolver; [print(f'  {p}') for p in get_resolver().url_patterns]" 2>&1 | Out-String
Add-Line $urlOut.Trim()

# ============================================================
#  BACKEND — DATA COUNTS
# ============================================================
Add-Header "BACKEND — DATA COUNTS"

$dataCounts = & $venvPython manage.py shell -c @"
from django.apps import apps
for a in apps.get_app_configs():
    for m in a.get_models():
        try:
            count = m.objects.count()
            print(f'{a.label}.{m.__name__}: {count}')
        except Exception as e:
            print(f'{a.label}.{m.__name__}: ERROR ({e.__class__.__name__})')
"@ 2>&1 | Out-String
Add-Line $dataCounts.Trim()

# ============================================================
#  BACKEND — USERS & CLIENTS
# ============================================================
Add-Header "BACKEND — USERS & CLIENTS"

$usersOut = & $venvPython manage.py shell -c @"
from core.models import User
for u in User.objects.all()[:30]:
    role_code = u.role.code if u.role else '-'
    role_name = u.role.name if u.role else '-'
    print(f'{u.id} | {u.email} | {u.username} | super={u.is_superuser} | role={role_code} ({role_name}) | tenant={u.tenant_id}')
"@ 2>&1 | Out-String
Add-Line $usersOut.Trim()

$clientsOut = & $venvPython manage.py shell -c @"
from core.models import Client
for c in Client.objects.all()[:20]:
    print(f'{c.id} | {c.company_name} | {c.email if hasattr(c, \"email\") else \"-\"} | tenant={c.tenant_id}')
"@ 2>&1 | Out-String
Add-Line $clientsOut.Trim()

# ============================================================
#  BACKEND — ROLES & PERMISSIONS
# ============================================================
Add-Header "BACKEND — ROLES & PERMISSIONS"

$rolesOut = & $venvPython manage.py shell -c @"
from core.models import Role
for r in Role.objects.all()[:30]:
    perms = [p for p in ['can_manage_users','can_manage_roles','can_view_audit_log','can_view_all_projects','can_create_project','can_edit_project','can_delete_project','can_communicate_with_client','can_invite_client','can_view_all_money'] if getattr(r, p, False)]
    print(f'{r.id} | {r.name} ({getattr(r, \"code\", \"-\")}) | perms: {len(perms)} | {perms[:5]}')
"@ 2>&1 | Out-String
Add-Line $rolesOut.Trim()

# ============================================================
#  FRONTEND — STRUCTURE
# ============================================================
Add-Header "FRONTEND — STRUCTURE"

Set-Location "$root\frontend"

Add-Sub "Pages"
$pages = Get-ChildItem -Path src\pages -Recurse -File -ErrorAction SilentlyContinue | Sort-Object FullName
$pages | ForEach-Object {
    $rel = $_.FullName.Replace("$root\frontend\src\pages\", "")
    $kb = [math]::Round($_.Length / 1KB, 1)
    Add-Line "  $rel ($kb KB)"
}

Add-Sub "Components"
$comps = Get-ChildItem -Path src\components -Recurse -File -ErrorAction SilentlyContinue | Sort-Object FullName
$comps | ForEach-Object {
    $rel = $_.FullName.Replace("$root\frontend\src\components\", "")
    $kb = [math]::Round($_.Length / 1KB, 1)
    Add-Line "  $rel ($kb KB)"
}

Add-Sub "Hooks"
$hooks = Get-ChildItem -Path src\hooks -File -ErrorAction SilentlyContinue | Sort-Object Name
$hooks | ForEach-Object { Add-Line "  $($_.Name) ($([math]::Round($_.Length/1KB,1)) KB)" }

Add-Sub "API clients"
$apis = Get-ChildItem -Path src\api -File -ErrorAction SilentlyContinue | Sort-Object Name
$apis | ForEach-Object { Add-Line "  $($_.Name) ($([math]::Round($_.Length/1KB,1)) KB)" }

Add-Sub "Context"
$ctx = Get-ChildItem -Path src\context -File -ErrorAction SilentlyContinue | Sort-Object Name
$ctx | ForEach-Object { Add-Line "  $($_.Name) ($([math]::Round($_.Length/1KB,1)) KB)" }

# ============================================================
#  FRONTEND — APP.JSX ROUTES
# ============================================================
Add-Header "FRONTEND — ROUTES"

$appFile = "src\App.jsx"
if (Test-Path $appFile) {
    Add-Sub "Routes in App.jsx"
    $appContent = Get-Content -Raw -Encoding utf8 $appFile
    $routeMatches = [regex]::Matches($appContent, 'path="([^"]+)"')
    $routeMatches | ForEach-Object { Add-Line "  $($_.Groups[1].Value)" }
    
    Add-Sub "Imports"
    $importMatches = [regex]::Matches($appContent, 'import\s+(\w+)\s+from\s+[''"]([^''"]+)[''"]')
    $importMatches | ForEach-Object { Add-Line "  $($_.Groups[1].Value) <- $($_.Groups[2].Value)" }
} else {
    Add-Line "  App.jsx not found"
}

# ============================================================
#  PROGRESS.JS
# ============================================================
Add-Header "PROGRESS.JS"

$progressFile = "$root\progress.js"
if (Test-Path $progressFile) {
    Add-Sub "Header values"
    $pgContent = Get-Content -Raw -Encoding utf8 $progressFile
    [regex]::Matches($pgContent, 'overallPercent:\s*(\d+)') | ForEach-Object { Add-Line "  overallPercent: $($_.Groups[1].Value)" }
    [regex]::Matches($pgContent, 'phase:\s*"([^"]*)"') | ForEach-Object { Add-Line "  phase: $($_.Groups[1].Value)" }
    [regex]::Matches($pgContent, 'updated:\s*"([^"]*)"') | ForEach-Object { Add-Line "  updated: $($_.Groups[1].Value)" }
    
    Add-Sub "Modules"
    $moduleMatches = [regex]::Matches($pgContent, 'name:\s*"([^"]+)"\s*,\s*\n\s*percent:\s*(\d+)\s*,\s*\n\s*status:\s*"([^"]+)"')
    $moduleMatches | ForEach-Object {
        Add-Line "  [$($_.Groups[2].Value)%] $($_.Groups[1].Value) — $($_.Groups[3].Value)"
    }
} else {
    Add-Line "  progress.js not found"
}

# ============================================================
#  RECENT MODIFICATIONS (LAST 48h)
# ============================================================
Add-Header "RECENT MODIFICATIONS (LAST 48h)"

Set-Location $root

Add-Sub "Backend (24h)"
$recentBe = Get-ChildItem -Path "$root\backend" -Recurse -Include "*.py" -ErrorAction SilentlyContinue | Where-Object {
    $_.LastWriteTime -gt (Get-Date).AddHours(-24) -and
    $_.FullName -notmatch '\.venv|__pycache__'
} | Sort-Object LastWriteTime -Descending | Select-Object -First 20
if ($recentBe) {
    $recentBe | ForEach-Object {
        Add-Line "  $($_.LastWriteTime.ToString('yyyy-MM-dd HH:mm')) | $($_.FullName.Replace($root,'')) | $([math]::Round($_.Length/1KB,1)) KB"
    }
} else {
    Add-Line "  (none)"
}

Add-Sub "Frontend (24h)"
$recentFe = Get-ChildItem -Path "$root\frontend\src" -Recurse -Include "*.jsx","*.js" -ErrorAction SilentlyContinue | Where-Object {
    $_.LastWriteTime -gt (Get-Date).AddHours(-24)
} | Sort-Object LastWriteTime -Descending | Select-Object -First 20
if ($recentFe) {
    $recentFe | ForEach-Object {
        Add-Line "  $($_.LastWriteTime.ToString('yyyy-MM-dd HH:mm')) | $($_.FullName.Replace($root,'')) | $([math]::Round($_.Length/1KB,1)) KB"
    }
} else {
    Add-Line "  (none)"
}

# ============================================================
#  PENDING WORK (TODOs in code)
# ============================================================
Add-Header "PENDING WORK (TODO/FIXME in code)"

Add-Sub "Backend TODOs"
$beTodos = Get-ChildItem -Path "$root\backend" -Recurse -Include "*.py" -ErrorAction SilentlyContinue | Where-Object {
    $_.FullName -notmatch '\.venv|__pycache__'
} | Select-String "TODO|FIXME|HACK" -ErrorAction SilentlyContinue | Select-Object -First 30
if ($beTodos) {
    $beTodos | ForEach-Object {
        $line = $_.Line.Trim()
        if ($line.Length -gt 100) { $line = $line.Substring(0,100) + "..." }
        Add-Line "  $($_.Filename):$($_.LineNumber) — $line"
    }
} else {
    Add-Line "  (none)"
}

Add-Sub "Frontend TODOs"
$feTodos = Get-ChildItem -Path "$root\frontend\src" -Recurse -Include "*.jsx","*.js" -ErrorAction SilentlyContinue | Select-String "TODO|FIXME|HACK" -ErrorAction SilentlyContinue | Select-Object -First 30
if ($feTodos) {
    $feTodos | ForEach-Object {
        $line = $_.Line.Trim()
        if ($line.Length -gt 100) { $line = $line.Substring(0,100) + "..." }
        Add-Line "  $($_.Filename):$($_.LineNumber) — $line"
    }
} else {
    Add-Line "  (none)"
}

# ============================================================
#  FILES SIZE SUMMARY
# ============================================================
Add-Header "FILES SUMMARY"

Add-Sub "Backend Python files count"
$beCount = (Get-ChildItem -Path "$root\backend" -Recurse -Include "*.py" -ErrorAction SilentlyContinue | Where-Object { $_.FullName -notmatch '\.venv|__pycache__|migrations' }).Count
Add-Line "  Backend .py files (excl. migrations): $beCount"

Add-Sub "Backend migrations count"
$migCount = (Get-ChildItem -Path "$root\backend" -Recurse -Include "*.py" -ErrorAction SilentlyContinue | Where-Object { $_.FullName -match 'migrations' -and $_.Name -ne '__init__.py' -and $_.FullName -notmatch '\.venv' }).Count
Add-Line "  Migration files: $migCount"

Add-Sub "Frontend JSX/JS count"
$feCount = (Get-ChildItem -Path "$root\frontend\src" -Recurse -Include "*.jsx","*.js" -ErrorAction SilentlyContinue).Count
Add-Line "  Frontend .jsx/.js files: $feCount"

Add-Sub "Docs count"
$docCount = (Get-ChildItem -Path "$root\docs" -Recurse -File -ErrorAction SilentlyContinue).Count
Add-Line "  Documentation files: $docCount"

# ============================================================
#  WRITE FILE
# ============================================================
$c | Out-File -FilePath $reportFile -Encoding utf8

Write-Host ""
Write-Host "================================================================" -ForegroundColor Green
Write-Host "  REPORT SAVED: $reportFile" -ForegroundColor Green
Write-Host "================================================================" -ForegroundColor Green
Write-Host ""
Write-Host "Line count: $($c.Count)" -ForegroundColor Yellow
Write-Host "File size: $([math]::Round((Get-Item $reportFile).Length/1KB, 1)) KB" -ForegroundColor Yellow
Write-Host ""
Write-Host "Now: Copy the content and paste to chat, or attach the file." -ForegroundColor Cyan