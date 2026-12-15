param(
    [ValidateSet("setup", "start", "stop", "check", "status", "demo", "demo-methods", "start-methods", "stop-methods", "demo-draw", "retest-live", "retest-check", "retest-shape", "retest-benchmark", "retest-blind", "pinbar", "shoulders")]
    [string]$Action = "start",
    [string]$StartDate = "2022-01-01",
    [string]$EndDate = "2025-12-31",
    [int[]]$Horizons = @(14),
    [ValidateSet("both", "bullish", "bearish")][string]$Direction = "both",
    [string[]]$Methods,
    [double]$Minimum = 0,
    [string]$OutputFolder,
    [switch]$Watch
)

# Windows development only. Keep the cluster, PID and logs outside version control.
$ErrorActionPreference = "Stop"
$localDir = Join-Path $PSScriptRoot ".local"
$api = Join-Path $PSScriptRoot "apps\api"
$python = Join-Path $api ".venv\Scripts\python.exe"
$pgBin = Join-Path $localDir "pgsql\bin"
$pgCtl = Join-Path $pgBin "pg_ctl.exe"
$data = Join-Path $localDir "pgdata"
$methodsServer = $Action.EndsWith("-methods")
$serverName = if ($methodsServer) { "methods" } else { "api" }
$port = if ($methodsServer) { 8101 } else { 8100 }
$pidFile = Join-Path $localDir "$serverName.pid"
$url = "http://127.0.0.1:$port"

function Invoke-Checked($Program, [string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program gagal (exit $LASTEXITCODE)." }
}

function Get-BackSketchServer([string]$pidFile = $script:pidFile) {
    if (Test-Path -LiteralPath $pidFile) {
        $record = Get-Content -LiteralPath $pidFile -Raw | ConvertFrom-Json
        $process = Get-Process -Id $record.id -ErrorAction SilentlyContinue
        if ($process -and $process.ProcessName -eq "python" -and
            $process.StartTime.ToFileTimeUtc().ToString() -eq $record.started) {
            return $process
        }
    }
}

function Test-BackSketchDatabase {
    if (!(Test-Path -LiteralPath (Join-Path $data "PG_VERSION"))) { return $false }
    & $pgCtl -D $data status *> $null
    return ($LASTEXITCODE -eq 0)
}

function Install-BackSketchTools {
    New-Item -Path $localDir -ItemType Directory -Force | Out-Null
    Invoke-Checked uv @("sync", "--locked", "--python", "3.12")
    if (!(Test-Path -LiteralPath $pgCtl)) {
        $archive = Join-Path $localDir "postgresql.zip"
        $source = "https://get.enterprisedb.com/postgresql/postgresql-17.12-4-windows-x64-binaries.zip"
        $sha = "a8cc32b7b87f849fe02f53a07a08f5f3fea1941bd607d347f1454e0502806a08"
        if (!(Test-Path -LiteralPath $archive) -or (Get-FileHash -LiteralPath $archive).Hash -ne $sha) {
            Invoke-Checked curl.exe @("--fail", "--location", "--show-error", "--output", $archive, $source)
        }
        if ((Get-FileHash -LiteralPath $archive).Hash -ne $sha) { throw "SHA-256 PostgreSQL berbeda." }
        Invoke-Checked tar.exe @("-xf", $archive, "-C", $localDir, "pgsql/bin", "pgsql/share", "pgsql/lib")
    }
}

function Start-BackSketchServer {
    if (Get-BackSketchServer) { return }
    if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) {
        throw "Port $port sedang dipakai proses lain."
    }
    $target = if ($methodsServer) { "scripts.methods_server:create --factory" } else { "app.main:app" }
    $server = Start-Process -FilePath $python -WorkingDirectory $api -WindowStyle Hidden -PassThru `
        -ArgumentList "-m uvicorn $target --host 127.0.0.1 --port $port --no-access-log" `
        -RedirectStandardError (Join-Path $localDir "$serverName.log") `
        -RedirectStandardOutput (Join-Path $localDir "$serverName.out")
    # On Windows the venv executable may launch a second Python process.
    for ($attempt = 0; $attempt -lt 60 -and !$server.HasExited; $attempt++) {
        Start-Sleep -Milliseconds 500
        try { $schema = Invoke-RestMethod "$url/openapi.json" -TimeoutSec 2 } catch { continue }
        if ($schema.info.title -ne "BackSketch") { throw "Layanan lain pada port $port." }
        $listener = Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort $port -State Listen
        $owner = Get-Process -Id $listener.OwningProcess
        if ($owner.Id -ne $server.Id -and
            (Get-CimInstance Win32_Process -Filter "ProcessId=$($owner.Id)").ParentProcessId -ne $server.Id) {
            throw "Proses API tidak cocok."
        }
        @{id=$owner.Id; started=$owner.StartTime.ToFileTimeUtc().ToString()} |
            ConvertTo-Json | Set-Content -LiteralPath $pidFile -Encoding ascii
        return
    }
    throw "API gagal aktif. Lihat .local\$serverName.log."
}

Push-Location -LiteralPath $api
$oldUtf8 = $env:PYTHONUTF8
$oldPath = $env:PYTHONPATH
try {
    $env:PYTHONUTF8 = "1"
    if ($Watch -and $Action -ne "retest-live") { throw "Gunakan -Watch dengan retest-live." }
    if ($Action -eq "shoulders") {
        Invoke-Checked $python @("-m", "scripts.shoulders_sol")
        return
    }
    if ($Action -eq "pinbar") {
        Invoke-Checked $python @("-m", "scripts.pinbar_v2")
        return
    }
    if ($Action -eq "retest-shape") {
        Invoke-Checked $python @("-m", "scripts.retest_tight")
        return
    }
    if ($Action -eq "retest-benchmark") {
        Invoke-Checked $python @("-m", "scripts.retest_benchmark")
        return
    }
    if ($Action -eq "retest-blind") {
        Invoke-Checked $python @("-m", "scripts.retest_blind")
        return
    }
    if ($Action -in @("retest-live", "retest-check")) {
        $params = @("-m", "scripts.retest_live")
        if ($Watch) { $params += "--watch" }
        elseif ($Action -eq "retest-live") { $params += "--live" }
        Invoke-Checked $python $params
        return
    }
    if ($Action -eq "demo-draw") {
        $params = @("-m", "scripts.draw_demo")
        if ($OutputFolder) {
            if (![IO.Path]::IsPathRooted($OutputFolder)) { $OutputFolder = Join-Path $PSScriptRoot $OutputFolder }
            $params += @("--audit", (Join-Path $OutputFolder "audit.json"))
        }
        Invoke-Checked $python $params
        return
    }
    if ($Action -eq "status") {
        "PostgreSQL aktif = $(Test-BackSketchDatabase)"
        "API aktif = $([bool](Get-BackSketchServer))"
        "API metode 3.1 aktif = $([bool](Get-BackSketchServer (Join-Path $localDir 'methods.pid')))"
        if (Get-BackSketchServer) { (Invoke-RestMethod "$url/api/v1/coins" -TimeoutSec 5).items }
        return
    }
    if ($Action -in @("stop","stop-methods")) {
        if (!$methodsServer) {
            $extra = Get-BackSketchServer (Join-Path $localDir "methods.pid")
            if ($extra) { Stop-Process -InputObject $extra; $extra.WaitForExit() }
        }
        $server = Get-BackSketchServer
        if ($server) { Stop-Process -InputObject $server; $server.WaitForExit() }
        if ($methodsServer) { return }
        if (Test-BackSketchDatabase) { Invoke-Checked $pgCtl @("-D", $data, "-m", "fast", "-w", "stop") }
        return
    }
    if ($Action -eq "setup") { Install-BackSketchTools }
    if (!(Test-Path -LiteralPath $pgCtl) -or !(Test-Path -LiteralPath $python)) {
        throw "Jalankan .\backsketch.ps1 setup terlebih dahulu."
    }
    Invoke-Checked $python @("-m", "scripts.windows_db", $Action)
    if (!$methodsServer) { Invoke-Checked $python @("-m", "alembic", "upgrade", "head") }
    if ($Action -eq "check") {
        Invoke-Checked $python @("-m", "alembic", "check")
        Invoke-Checked $python @("-m", "pytest", "-q")
        $env:PYTHONPATH = $api
        Set-Location -LiteralPath (Join-Path $PSScriptRoot "research\pre-v3")
        foreach ($line in (Get-Content -LiteralPath "metrics.sha256","protocol.sha256")) {
            $hash, $name = $line -split "  "
            if ((Get-FileHash -LiteralPath $name).Hash -ne $hash) { throw "Checksum berbeda untuk $name." }
        }
        Invoke-Checked $python @("-m", "pytest", "-q", "test_study.py", "test_audit.py")
        $env:PYTHONPATH = "$api;$((Get-Location).Path)"
        Set-Location -LiteralPath (Join-Path $PSScriptRoot "research\v3-evidence")
        foreach ($line in (Get-Content -LiteralPath "checksums.sha256")) {
            $hash, $name = $line -split "  "
            if ((Get-FileHash -LiteralPath $name).Hash -ne $hash) { throw "Checksum berbeda untuk $name." }
        }
        Invoke-Checked $python @("-m", "pytest", "-q", "test_evidence.py")
        return
    }
    Start-BackSketchServer
    $coin = (Invoke-RestMethod "$url/api/v1/coins" -TimeoutSec 5).items[0]
    if ($coin.coin_id -ne "solana") { throw "Katalog SOL gagal dimuat." }
    "BackSketch aktif di $url/docs"
    if ($Action -eq "demo") { Invoke-Checked $python @("-m", "scripts.demo") }
    if ($Action -eq "demo-methods") {
        $params = @("-m", "scripts.methods_demo", "--start", $StartDate, "--end", $EndDate,
            "--direction", $Direction.ToLowerInvariant(), "--minimum",
            $Minimum.ToString([Globalization.CultureInfo]::InvariantCulture), "--horizons") + $Horizons
        if ($Methods) { $params += @("--methods") + $Methods }
        if ($OutputFolder) {
            if (![IO.Path]::IsPathRooted($OutputFolder)) { $OutputFolder = Join-Path $PSScriptRoot $OutputFolder }
            $params += @("--out", $OutputFolder)
        }
        Invoke-Checked $python $params
    }
} finally {
    $env:PYTHONUTF8 = $oldUtf8
    $env:PYTHONPATH = $oldPath
    Pop-Location
}
