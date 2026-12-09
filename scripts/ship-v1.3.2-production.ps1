# TC-NET-CERT v1.3.2 — producción. Ejecutar SOLO tras PILOT_PASS confirmado en LAB-002.
# Requiere: gh auth login (o $env:GH_TOKEN con scope repo).
# Orden obligatorio: merge main → tag → GitHub Release (wheel) → verificar download → fleet-manifest → push.
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

$WHL = "dist\tc_net_cert-1.3.2-py3-none-any.whl"
$SHA_FILE = "dist\tc_net_cert-1.3.2-py3-none-any.whl.sha256"
if (-not (Test-Path $WHL)) { python -m build --wheel }
$hash = (certutil -hashfile $WHL SHA256 | Select-String "^[0-9a-f]{64}$").Line.Trim()
"${hash}  tc_net_cert-1.3.2-py3-none-any.whl" | Set-Content -Encoding utf8NoBOM $SHA_FILE

gh auth status | Out-Null
python -m unittest discover -s tests -v

Write-Host ">>> Merge hotfix/lab-database-contract → main"
git fetch origin
git checkout main
git pull origin main
git merge --no-ff origin/hotfix/lab-database-contract -m "merge: hotfix lab database contract for v1.3.2"
git push origin main

Write-Host ">>> Tag v1.3.2 y GitHub Release (antes del manifiesto OTA)"
git tag -a v1.3.2 -m "tc-net-cert v1.3.2 — lab database contract"
git push origin v1.3.2
gh release create v1.3.2 --repo UrbanoTCW24/tc-net-cert `
  --title "v1.3.2 — lab database contract" `
  --notes "Fix ont_runs sync; skip ERP homonym lab_certification_runs; bounded listed_run_ids. Rollback: v1.3.1 wheel." `
  $WHL $SHA_FILE

Write-Host ">>> Verificar descarga"
curl.exe -fsSL -o $env:TEMP\prod132.whl `
  "https://github.com/UrbanoTCW24/tc-net-cert/releases/download/v1.3.2/tc_net_cert-1.3.2-py3-none-any.whl"
$dl = (certutil -hashfile $env:TEMP\prod132.whl SHA256 | Select-String "^[0-9a-f]{64}$").Line.Trim()
if ($dl -ne $hash) { throw "SHA256 download mismatch: $dl vs $hash" }

Write-Host ">>> Actualizar release/fleet-manifest.json en main"
$manifest = @{
  version   = "1.3.2"
  url       = "https://github.com/UrbanoTCW24/tc-net-cert/releases/download/v1.3.2/tc_net_cert-1.3.2-py3-none-any.whl"
  mandatory = $false
  channel   = "lab"
  sha256    = $hash
  wheel     = "tc_net_cert-1.3.2-py3-none-any.whl"
  note      = "v1.3.2: contrato ont_runs; ERP homónimo omitido; actualizar con banco libre."
} | ConvertTo-Json -Depth 5
$manifest | Set-Content release\fleet-manifest.json -Encoding utf8
git add release\fleet-manifest.json
git commit -m "release: fleet-manifest v1.3.2 OTA"
git push origin main
Write-Host "Listo. Estaciones: panel «Buscar actualización» o install-online cuando no haya prueba activa."