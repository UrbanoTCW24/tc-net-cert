# LAB-005 — Fleet operational validation (A–H)

See [FLEET-AGENT-STABILITY-FREEZE.md](FLEET-AGENT-STABILITY-FREEZE.md). Record timestamps in [TC_LAB_FLEET_OPERATIONAL_STABLE.md](../artifacts/certification/TC_LAB_FLEET_OPERATIONAL_STABLE.md).

| ID | Procedure |
|----|-----------|
| A | HQ `GET /api/admin/stations` → `installed_version` 1.3.8 |
| B | During recovery only: `systemctl cat tc-net-cert-fleet-agent.service` shows `central_poll` |
| C | `fleet-comm-unblock.sh` without reinstalling certificador |
| D | 30 consecutive minutes: heartbeats ~every 2 min, `online` true |
| E | Authorized reboot |
| F | 15–20 min post-reboot, no SSH: `online` true |
| G | HQ enqueue single `diagnostics` for LAB-005 |
| H | Command `completed`, result JSON includes `app_version` 1.3.8 |

**Do not** enqueue `ota_update` on LAB-005 until stability PASS and explicit pilot plan.