#Requires -Version 5.1
# MRKT Analyzer -- starter.
# - kills anything on :8000 / :3000
# - installs deps on first run
# - opens two log windows (backend + frontend)
# - waits for the dashboard to be up, then opens the browser

$ErrorActionPreference = 'Stop'
$Root        = $PSScriptRoot
$BackendDir  = Join-Path $Root 'backend'
$FrontendDir = Join-Path $Root 'frontend'

function Write-Step($msg) { Write-Host "`n> $msg" -ForegroundColor Cyan }
function Write-OK($msg)   { Write-Host "  ok  $msg" -ForegroundColor Green }
function Write-Warn($msg) { Write-Host "  !   $msg" -ForegroundColor Yellow }
function Write-Fail($msg) { Write-Host "  X   $msg" -ForegroundColor Red }

function Test-Cmd($name) { $null -ne (Get-Command $name -ErrorAction SilentlyContinue) }

function Stop-Port([int]$port) {
    $conns = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if (-not $conns) { return }
    foreach ($c in $conns) {
        try {
            Stop-Process -Id $c.OwningProcess -Force -ErrorAction Stop
            Write-OK "killed pid $($c.OwningProcess) on :$port"
        } catch {
            Write-Warn "could not stop pid $($c.OwningProcess) on :$port"
        }
    }
}

function Stop-ZombiePythonWorkers {
    Get-Process python -ErrorAction SilentlyContinue | ForEach-Object {
        $cmd = (Get-CimInstance Win32_Process -Filter "ProcessId=$($_.Id)").CommandLine
        if ($cmd -and $cmd -like '*multiprocessing*') {
            try {
                Stop-Process -Id $_.Id -Force -ErrorAction Stop
                Write-OK "killed zombie worker pid $($_.Id)"
            } catch {}
        }
    }
}

function Wait-Http($url, [int]$timeoutSec = 60) {
    $sw = [Diagnostics.Stopwatch]::StartNew()
    while ($sw.Elapsed.TotalSeconds -lt $timeoutSec) {
        try {
            $r = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
            if ($r.StatusCode -lt 500) { return $true }
        } catch {}
        Start-Sleep -Milliseconds 700
    }
    return $false
}

Write-Host ""
Write-Host "MRKT Analyzer starter" -ForegroundColor White
Write-Host "---------------------" -ForegroundColor DarkGray

# 1. Preflight
Write-Step "checking tools"
if (-not (Test-Cmd 'python')) { Write-Fail "python not found in PATH"; exit 1 } else { Write-OK "python" }
if (-not (Test-Cmd 'node'))   { Write-Fail "node not found in PATH";   exit 1 } else { Write-OK "node" }
if (-not (Test-Cmd 'npm'))    { Write-Fail "npm not found in PATH";    exit 1 } else { Write-OK "npm" }

# 2. .env sanity
Write-Step "checking backend/.env"
$envFile = Join-Path $BackendDir '.env'
if (-not (Test-Path $envFile)) {
    Write-Warn "backend\.env missing -- copying from .env.example"
    Copy-Item (Join-Path $BackendDir '.env.example') $envFile
}
$envText = Get-Content $envFile -Raw
$hasInit = $envText -match '(?m)^MRKT_INIT_DATA=.+\S'
$hasTok  = $envText -match '(?m)^MRKT_TOKEN=.+\S'
if (-not ($hasInit -or $hasTok)) {
    Write-Warn "no MRKT_INIT_DATA / MRKT_TOKEN in .env -- collector will be silent"
    Write-Warn "get initData from Telegram Web + MRKT WebApp:"
    Write-Warn "  F12 > Console > copy(window.Telegram.WebApp.initData)"
} else {
    if ($hasInit) { Write-OK "auth mode: initData (dynamic)" } else { Write-OK "auth mode: static token" }
}

# 3. Free ports
Write-Step "freeing ports :8000 and :3000"
Stop-Port 8000
Stop-Port 3000
Stop-ZombiePythonWorkers
Start-Sleep -Seconds 1

# 4. Backend deps
Write-Step "backend deps (pip install)"
Push-Location $BackendDir
try {
    & python -m pip install --quiet --disable-pip-version-check -r requirements.txt
    if ($LASTEXITCODE -ne 0) { Write-Fail "pip install failed"; exit 1 }
    Write-OK "requirements.txt satisfied"
} finally { Pop-Location }

# 5. Frontend deps (only on first run -- node_modules missing)
Write-Step "frontend deps (npm install if needed)"
$nodeModules = Join-Path $FrontendDir 'node_modules'
if (-not (Test-Path $nodeModules)) {
    Write-Warn "node_modules missing -- running npm install (2-3 min the first time)"
    Push-Location $FrontendDir
    try {
        & npm install --no-audit --no-fund --loglevel=error
        if ($LASTEXITCODE -ne 0) { Write-Fail "npm install failed"; exit 1 }
        Write-OK "npm install done"
    } finally { Pop-Location }
} else {
    Write-OK "node_modules present"
}

# 6. Launch backend in its own window
Write-Step "starting backend on http://127.0.0.1:8000"
$backendCmd = "cd '$BackendDir'; `$Host.UI.RawUI.WindowTitle = 'MRKT Backend :8000'; python -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
Start-Process powershell -ArgumentList '-NoExit', '-NoProfile', '-Command', $backendCmd | Out-Null

if (Wait-Http 'http://127.0.0.1:8000/api/health' 45) {
    Write-OK "backend ready"
} else {
    Write-Fail "backend did not respond within 45s -- check its window"
    exit 1
}

# 7. Launch frontend in its own window
Write-Step "starting frontend on http://localhost:3000"
$frontendCmd = "cd '$FrontendDir'; `$Host.UI.RawUI.WindowTitle = 'MRKT Frontend :3000'; npm run dev"
Start-Process powershell -ArgumentList '-NoExit', '-NoProfile', '-Command', $frontendCmd | Out-Null

if (Wait-Http 'http://localhost:3000' 90) {
    Write-OK "frontend ready"
} else {
    Write-Fail "frontend did not respond within 90s -- check its window"
    exit 1
}

# 8. Open browser
Write-Step "opening dashboard in browser"
Start-Process 'http://localhost:3000'

Write-Host ""
Write-Host "All set." -ForegroundColor Green
Write-Host "  Dashboard : http://localhost:3000" -ForegroundColor White
Write-Host "  API docs  : http://127.0.0.1:8000/docs" -ForegroundColor White
Write-Host ""
Write-Host "Two log windows are now open (backend + frontend)." -ForegroundColor DarkGray
Write-Host "Close them when you are done. This launcher window will exit in 5s." -ForegroundColor DarkGray
Start-Sleep -Seconds 5
