#Requires -Version 5.1
<#
.SYNOPSIS
  Administración remota TC-NET-CERT: migración/OTA + evidencia + confirmación central.

.EXAMPLE
  .\scripts\fleet-bootstrap.ps1 -InventoryPath fleet\stations.json -PilotOnly -PilotLabId LAB-002
  .\scripts\fleet-bootstrap.ps1 -InventoryPath fleet\stations.json -EvidencePath artifacts\certification\fleet_run.json
  .\scripts\fleet-bootstrap.ps1 -Mode VerifyOnly -InventoryPath fleet\stations.json
#>
param(
    [string]$InventoryPath = "fleet\stations.json",
    [ValidateSet("Migrate", "VerifyOnly", "OtaOnly")]
    [string]$Mode = "Migrate",
    [switch]$PilotOnly,
    [string]$PilotLabId = "LAB-002",
    [string[]]$OnlyLabIds = @("LAB-002", "LAB-005"),
    [string]$Repo = "UrbanoTCW24/tc-net-cert",
    [int]$ConnectTimeoutSec = 25,
    [string]$EvidencePath = "",
    [string]$SupabaseEnvPath = ""
)

$ErrorActionPreference = "Continue"

function Expand-DefaultPath([string]$Path) {
    if ($Path -match '%USERPROFILE%') {
        return $Path.Replace('%USERPROFILE%', $env:USERPROFILE)
    }
    return $Path
}

if (-not (Test-Path -LiteralPath $InventoryPath)) {
    Write-Error "No existe inventario: $InventoryPath (copie fleet/stations.json.example)"
}

$inv = Get-Content -LiteralPath $InventoryPath -Raw -Encoding UTF8 | ConvertFrom-Json
$defaults = $inv.defaults
$stations = @($inv.stations)

if ($PilotOnly) {
    $stations = $stations | Where-Object { $_.lab_id -eq $PilotLabId }
    if (-not $stations) { Write-Error "Piloto $PilotLabId no está en el inventario." }
} elseif ($OnlyLabIds.Count -gt 0 -and $Mode -ne "VerifyOnly") {
    $set = [System.Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
    foreach ($id in $OnlyLabIds) { [void]$set.Add($id) }
    $stations = $stations | Where-Object { $set.Contains($_.lab_id) }
}

$branch = $defaults.raw_branch
$manifestUrl = $defaults.pilot_manifest_url
$sshUser = $defaults.ssh_user
$sshPort = if ($defaults.ssh_port) { [int]$defaults.ssh_port } else { 22 }
$identityFile = Expand-DefaultPath ([string]$defaults.ssh_identity_file)
$sshExtra = @()
if ($identityFile -and (Test-Path -LiteralPath $identityFile)) {
    $sshExtra = @("-i", $identityFile)
}

$rawBase = "https://raw.githubusercontent.com/$Repo/$branch"
$migrateUrl = "$rawBase/scripts/fleet-legacy-migrate.sh"
$postCheckUrl = "$rawBase/scripts/fleet-post-check.sh"

function Invoke-StationSsh {
    param([string]$Target, [string]$RemoteCommand)
    $sshArgs = @(
        "-o", "BatchMode=yes",
        "-o", "StrictHostKeyChecking=accept-new",
        "-o", "ConnectTimeout=$ConnectTimeoutSec",
        "-p", $sshPort
    ) + $sshExtra + @($Target, $RemoteCommand)
    & ssh @sshArgs 2>&1
}

$results = [System.Collections.Generic.List[object]]::new()
$startedAt = (Get-Date).ToUniversalTime().ToString("o")

foreach ($st in $stations) {
    $lab = [string]$st.lab_id
    $stationHostname = [string]$st.hostname
    $ip = [string]$st.management_ip
    $target = "${sshUser}@${ip}"
    $row = [ordered]@{
        lab_id              = $lab
        hostname            = $stationHostname
        management_ip       = $ip
        mode                = $Mode
        previous_version    = ""
        installed_version   = ""
        station_code        = ""
        tool_number         = ""
        bench_layout        = ""
        port_count          = 0
        ota_ready           = $false
        fleet_agent_active  = $false
        status              = "error"
        registry_sync       = $false
        central_confirmed   = $false
        errors              = ""
        post_check          = $null
    }

    Write-Host "`n=== $lab ($ip) [$Mode] ===" -ForegroundColor Cyan
    try {
        if ($Mode -eq "VerifyOnly") {
            $remoteCmd = "curl -fsSL '$postCheckUrl' -o /tmp/fleet-post-check.sh && chmod 755 /tmp/fleet-post-check.sh && sudo bash /tmp/fleet-post-check.sh"
        } elseif ($Mode -eq "OtaOnly") {
            $remoteCmd = @(
                "curl -fsSL '${rawBase}/scripts/repair-station-ota.sh' -o /tmp/repair-station-ota.sh",
                "chmod 755 /tmp/repair-station-ota.sh",
                "sudo env TC_NET_CERT_RAW_BRANCH='$branch' TC_NET_CERT_PILOT_MANIFEST_URL='$manifestUrl' bash /tmp/repair-station-ota.sh --apply-pilot"
            ) -join " && "
        } else {
            $remoteCmd = @(
                "curl -fsSL '$migrateUrl' -o /tmp/fleet-legacy-migrate.sh",
                "chmod 755 /tmp/fleet-legacy-migrate.sh",
                "sudo env TC_NET_CERT_RAW_BRANCH='$branch' TC_NET_CERT_PILOT_MANIFEST_URL='$manifestUrl' TC_NET_CERT_EXPECTED_LAB_ID='$lab' bash /tmp/fleet-legacy-migrate.sh"
            ) -join " && "
        }

        $output = Invoke-StationSsh -Target $target -RemoteCommand $remoteCmd
        $jsonLine = @($output | Where-Object { $_ -match '^\s*\{' } | Select-Object -Last 1)
        if (-not $jsonLine) { throw "Sin JSON de respuesta: $output" }
        $parsed = $jsonLine | ConvertFrom-Json

        if ($Mode -eq "VerifyOnly") {
            $row.installed_version = $parsed.app_version
            $row.station_code = $parsed.station_code
            $row.tool_number = $parsed.tool_number
            $row.bench_layout = $parsed.bench_layout
            $row.port_count = [int]$parsed.port_count
            $row.ota_ready = [bool]$parsed.ota_ready
            $row.fleet_agent_active = [bool]$parsed.fleet_agent_active
            $row.post_check = $parsed
            $row.status = if ($parsed.ok) { "ok" } else { "error" }
        } else {
            $row.previous_version = $parsed.previous_version
            $row.installed_version = $parsed.installed_version
            $row.station_code = $parsed.station_code
            $row.tool_number = $parsed.tool_number
            $row.status = $parsed.status
            $row.registry_sync = [bool]$parsed.registry_sync
            if ($parsed.errors -and $parsed.errors.Count -gt 0) {
                $row.errors = ($parsed.errors -join "; ")
            }
            $pcOut = Invoke-StationSsh -Target $target -RemoteCommand "curl -fsSL '$postCheckUrl' -o /tmp/fleet-post-check.sh && chmod 755 /tmp/fleet-post-check.sh && sudo bash /tmp/fleet-post-check.sh"
            $pcLine = @($pcOut | Where-Object { $_ -match '^\s*\{' } | Select-Object -Last 1)
            if ($pcLine) {
                $pc = $pcLine | ConvertFrom-Json
                $row.bench_layout = $pc.bench_layout
                $row.port_count = [int]$pc.port_count
                $row.ota_ready = [bool]$pc.ota_ready
                $row.fleet_agent_active = [bool]$pc.fleet_agent_active
                $row.post_check = $pc
            }
        }

        if ($row.station_code -eq $lab -and $row.ota_ready) {
            $row.central_confirmed = $true
        }

        if ($row.status -eq "ok") {
            Write-Host "$lab OK v$($row.installed_version) $($row.station_code) $($row.tool_number) LAN=$($row.bench_layout)/$($row.port_count)" -ForegroundColor Green
        } else {
            Write-Warning "$lab : $($row.errors)"
        }
    } catch {
        $row.errors = $_.Exception.Message
        if ($row.errors -match "ssh:") { $row.errors = $row.errors }
        Write-Warning "$lab falló: $($row.errors)"
    }
    $results.Add([pscustomobject]$row)
}

Write-Host "`n--- Resumen administración remota ---" -ForegroundColor Yellow
$results | Format-Table -AutoSize lab_id, management_ip, previous_version, installed_version, station_code, tool_number, bench_layout, ota_ready, status, central_confirmed, errors

$evidence = @{
    started_at = $startedAt
    finished_at = (Get-Date).ToUniversalTime().ToString("o")
    mode = $Mode
    manifest_url = $manifestUrl
    stations = @($results)
    pass = (-not @($results | Where-Object { $_.status -ne "ok" }).Count)
}

if ($EvidencePath) {
    $dir = Split-Path -Parent $EvidencePath
    if ($dir -and -not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
    $evidence | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $EvidencePath -Encoding UTF8
    Write-Host "Evidencia: $EvidencePath"
}

if ($SupabaseEnvPath -and (Test-Path -LiteralPath $SupabaseEnvPath)) {
    $confirmScript = Join-Path $PSScriptRoot "fleet-central-confirm.py"
    if (Test-Path $confirmScript) {
        Write-Host "`n--- Confirmación Supabase (central) ---" -ForegroundColor Yellow
        $cfArgs = @("--env", $SupabaseEnvPath, "--min-version", "1.3.6")
        if ($EvidencePath) { $cfArgs += @("--evidence", $EvidencePath) }
        & python $confirmScript @cfArgs
    }
}

$failed = @($results | Where-Object { $_.status -ne "ok" })
if ($failed.Count -gt 0) { exit 1 }
exit 0