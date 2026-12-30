# Configura variables Production en Vercel sin imprimir secretos.
# Uso: .\scripts\configure-vercel-production.ps1
$ErrorActionPreference = "Stop"
$FleetRoot = Split-Path $PSScriptRoot -Parent
$ErpEnv = Join-Path $env:USERPROFILE "TC-ERP\.env.local"
$SecretsDir = Join-Path $FleetRoot ".secrets"
$Vault = Join-Path $SecretsDir "CREDENTIALS-VAULT.local"
$ManifestUrl = "https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/release/fleet-manifest.pilot.json"

if (-not (Test-Path $ErpEnv)) { throw "Falta $ErpEnv" }

$map = @{}
Get-Content $ErpEnv | ForEach-Object {
    if ($_ -match '^\s*([^#=]+)=(.*)$') { $map[$matches[1].Trim()] = $matches[2].Trim() }
}
$supabaseUrl = $map['NEXT_PUBLIC_SUPABASE_URL']
$serviceRole = $map['SUPABASE_SERVICE_ROLE_KEY']
if (-not $supabaseUrl -or -not $serviceRole) { throw "SUPABASE_URL o SERVICE_ROLE ausente en TC-ERP .env.local" }

New-Item -ItemType Directory -Force -Path $SecretsDir | Out-Null
$adminKey = & python -c "import secrets; print(secrets.token_urlsafe(32))"
$operatorKey = & python -c "import secrets; print(secrets.token_urlsafe(32))"

$vaultContent = @"
# TC-LAB Fleet Central — vault local (NO GIT)
# Ubicacion: fleet-central/.secrets/CREDENTIALS-VAULT.local
SUPABASE_URL=$supabaseUrl
SUPABASE_SERVICE_ROLE_KEY=$serviceRole
FLEET_ADMIN_API_KEY=$adminKey
FLEET_OPERATOR_API_KEY=$operatorKey
FLEET_PILOT_MANIFEST_URL=$ManifestUrl
"@
Set-Content -LiteralPath $Vault -Value $vaultContent -Encoding UTF8

function Set-VercelEnv([string]$Name, [string]$Value) {
    $Value | npx vercel env add $Name production --force --yes --sensitive --non-interactive *> $null
    if ($LASTEXITCODE -ne 0) { throw "vercel env add fallo: $Name" }
}

Push-Location $FleetRoot
try {
    Set-VercelEnv "SUPABASE_URL" $supabaseUrl
    Set-VercelEnv "SUPABASE_SERVICE_ROLE_KEY" $serviceRole
    Set-VercelEnv "FLEET_ADMIN_API_KEY" $adminKey
    Set-VercelEnv "FLEET_OPERATOR_API_KEY" $operatorKey
    Set-VercelEnv "FLEET_PILOT_MANIFEST_URL" $ManifestUrl
    Write-Output "OK: variables Vercel Production configuradas."
    Write-Output "OK: vault en $Vault"
}
finally {
    Pop-Location
}