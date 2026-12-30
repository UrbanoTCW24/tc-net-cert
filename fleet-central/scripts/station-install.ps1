# HQ (Cursor / Windows): muestra o ejecuta el instalador único en una estación LAB.
# Uso:
#   .\scripts\station-install.ps1
#   .\scripts\station-install.ps1 -StationHost lab-002.local -SshUser lab-002
param(
    [string]$StationHost = "",
    [string]$SshUser = "",
    [string]$BootstrapBranch = "release/1.3.3",
    [switch]$CopyToClipboard
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$BootstrapPath = Join-Path $RepoRoot "release\fleet-central-bootstrap.json"

if (-not (Test-Path $BootstrapPath)) {
    Write-Error "No existe $BootstrapPath"
}

$boot = Get-Content $BootstrapPath -Raw | ConvertFrom-Json
$repo = $boot.github_repo
$central = $boot.fleet_central_url
$installUrl = "https://raw.githubusercontent.com/$repo/$BootstrapBranch/scripts/install-fleet-station.sh"
$oneLiner = @"
curl -fsSL $installUrl | sudo bash -s -- $central
"@.Trim()

Write-Host ""
Write-Host "=== TC-LAB Fleet Central — instalador en estacion (una vez) ===" -ForegroundColor Cyan
Write-Host "Dashboard HQ: $central"
Write-Host "Clave admin:  fleet-central\.secrets\CREDENTIALS-VAULT.local (FLEET_ADMIN_API_KEY)"
Write-Host ""
Write-Host "En la PC del LAB (legacy 1.3.x o ya en 1.3.7):" -ForegroundColor Yellow
Write-Host $oneLiner
Write-Host ""

if ($CopyToClipboard) {
    Set-Clipboard -Value $oneLiner
    Write-Host "(Comando copiado al portapapeles)" -ForegroundColor Green
}

if ($StationHost) {
    if (-not $SshUser) {
        $SshUser = $StationHost.Split(".")[0]
    }
    Write-Host "SSH -> ${SshUser}@${StationHost} ..." -ForegroundColor Cyan
    ssh "${SshUser}@${StationHost}" $oneLiner
}

Write-Host ""
Write-Host "PC nueva: install-online.sh (wheel $($boot.new_station.wheel_tag)) + mismo install-fleet-station.sh"
Write-Host "Doc: docs/FLEET-CENTRAL-ENROLL.md"
Write-Host ""