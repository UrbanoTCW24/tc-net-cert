# Pre-release v1.3.2-rc.1 (piloto LAB-002)

**No activa OTA general.** `release/fleet-manifest.json` en `main` permanece en **1.3.1**.

## Artefactos (commit `5693022`)

| Item | Valor |
|------|--------|
| Rama | `hotfix/lab-database-contract` |
| Wheel | `tc_net_cert-1.3.2-py3-none-any.whl` |
| SHA256 (wheel, build desde `5693022` limpio) | `075b282981f2e2b4bf8f404ad5b2ee65418b792506ee40b08462010f87c72f62` |
| Checksum file | `dist/tc_net_cert-1.3.2-py3-none-any.whl.sha256` |

Verificación código ↔ wheel (ejemplo):

```bash
git checkout 5693022
python -m build --wheel
sha256sum dist/tc_net_cert-1.3.2-py3-none-any.whl
python -c "
import hashlib, zipfile, subprocess
ref = subprocess.check_output(
    ['git', 'show', '5693022:package-overlay/tc_net_cert/storage/supabase_runs.py']
)
whl = zipfile.ZipFile('dist/tc_net_cert-1.3.2-py3-none-any.whl').read('tc_net_cert/storage/supabase_runs.py')
assert hashlib.sha256(ref).hexdigest() == hashlib.sha256(whl).hexdigest()
print('wheel source matches commit')
"
```

## Crear pre-release en GitHub

Desde el repo con `gh` autenticado:

```bash
cd tc-net-cert
git fetch origin hotfix/lab-database-contract
git checkout hotfix/lab-database-contract

gh release create v1.3.2-rc.1 \
  --repo UrbanoTCW24/tc-net-cert \
  --prerelease \
  --target hotfix/lab-database-contract \
  --title "v1.3.2-rc.1 — LAB-002 pilot (database contract)" \
  --notes-file - <<'EOF'
Pre-release for LAB-002 pilot only. Do not promote fleet-manifest on main until pilot sign-off.

- Fix 42703 / 42P01 / 42P10 / bounded listed_run_ids
- cloud_sync + historial ont_runs vs ERP pending

SHA256: 075b282981f2e2b4bf8f404ad5b2ee65418b792506ee40b08462010f87c72f62
Rollback: v1.3.1 wheel on GitHub Releases.
EOF

gh release upload v1.3.2-rc.1 \
  dist/tc_net_cert-1.3.2-py3-none-any.whl \
  dist/tc_net_cert-1.3.2-py3-none-any.whl.sha256
```

## Verificar descarga del asset

```bash
curl -fsSL -o /tmp/tc_net_cert-1.3.2-rc1.whl \
  "https://github.com/UrbanoTCW24/tc-net-cert/releases/download/v1.3.2-rc.1/tc_net_cert-1.3.2-py3-none-any.whl"
sha256sum /tmp/tc_net_cert-1.3.2-rc1.whl
# debe ser 075b282981f2e2b4bf8f404ad5b2ee65418b792506ee40b08462010f87c72f62
```

## Rollback wheel (producción actual)

- **v1.3.1:** https://github.com/UrbanoTCW24/tc-net-cert/releases/download/v1.3.1/tc_net_cert-1.3.1-py3-none-any.whl
- Instalación piloto: `docs/PILOT-LAB-002-V1.3.2.md`
- Contrato DB: `docs/ERP-ONT-RUNS-CONTRACT.md`