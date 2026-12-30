# Muestra el comando GitHub para enrolar una estación en Fleet Central (no requiere repo local).
param(
    [string]$StationHost = "",
    [string]$SshUser = "",
    [string]$BootstrapBranch = "release/1.3.3",
    [switch]$CopyToClipboard
)

$ErrorActionPreference = "Stop"
$Repo = "UrbanoTCW24/tc-net-cert"
$BootstrapUrl = "https://raw.githubusercontent.com/$Repo/$BootstrapBranch/release/fleet-central-bootstrap.json"

try {
    $boot = Invoke-RestMethod -Uri $BootstrapUrl -UseBasicParsing
} catch {
    Write-Error "No se pudo leer $BootstrapUrl — revise red o rama $BootstrapBranch"
}

$central = $boot.fleet_central_url
$installUrl = if ($boot.install_script_url) {
    $boot.install_script_url
} else {
    "https://raw.githubusercontent.com/$Repo/$BootstrapBranch/scripts/install-fleet-station.sh"
}

$oneLiner = "curl -fsSL $installUrl | sudo bash"

Write-Host ""
Write-Host "=== Fleet Central — enroll en estacion (GitHub) ===" -ForegroundColor Cyan
Write-Host "Bootstrap: $BootstrapUrl"
Write-Host "Dashboard: $central"
Write-Host ""
Write-Host "En la PC LAB:" -ForegroundColor Yellow
Write-Host $oneLiner
Write-Host ""

if ($CopyToClipboard) {
    Set-Clipboard -Value $oneLiner
    Write-Host "(Copiado al portapapeles)" -ForegroundColor Green
}

if ($StationHost) {
    if (-not $SshUser) { $SshUser = $StationHost.Split(".")[0] }
    ssh "${SshUser}@${StationHost}" $oneLiner
}

Write-Host "Doc: https://github.com/$Repo/blob/$BootstrapBranch/docs/FLEET-STATION-INSTALL.md"
Write-Host ""