# Fleet agent stability — development freeze

**Until dictamen:** `TC_LAB_FLEET_OPERATIONAL_STABLE` **PASS** on LAB-005.

## Stopped

- Fleet Central UIX changes beyond stability fixes already deployed
- LAN autoconfig features and panel “Buscar actualización” UX work
- New GitHub Release tags / pilot manifest bumps (v1.3.9+)
- Mass OTA or new OTA on LAB-005 (piloto `65544080` already completed)
- TC-ERP changes

## Allowed

- Agent/systemd/scripts fixes on branch `release/1.3.3` (GitHub raw, no semver release)
- `fleet-comm-unblock.sh` once per station recovery
- Remote `diagnostics` from Fleet Central (certification test H)
- Evidence updates in `artifacts/certification/TC_LAB_FLEET_OPERATIONAL_STABLE.md`

## Architecture (install / run / recover)

| Layer | Trigger | Must not |
|-------|---------|----------|
| **Install** | enroll, `apply-update`, `TC_FLEET_SYSTEMD_INSTALL=1` | — |
| **Run** | timer → `python3 -m tc_net_cert.fleet.central_poll` | curl scripts, `daemon-reload`, restart timer |
| **Recover** | `fleet-comm-unblock.sh` | Become part of periodic poll |

## LAB-005 one-shot recovery

```bash
curl -fsSL "https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/fleet-comm-unblock.sh" | sudo bash
```

Then: 30 min HQ observation, authorized reboot test, one remote `diagnostics`.