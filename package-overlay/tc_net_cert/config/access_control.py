"""Remote operational access control managed from TC-LAB Fleet Central / Supabase.

Important design invariant:
- Lack of Internet NEVER locks out an enabled station.
- Once HQ revokes permission (is_enabled=false via Fleet Central command or Supabase),
  the revoked state persists locally on disk (survives reboot & unplugging Internet)
  until HQ explicitly grants permission again (is_enabled=true).
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path

ACCESS_STATE_PATH = Path("/var/lib/tc-net-cert/access_state.json")
DEFAULT_REASON = "Estación suspendida desde TC-LAB Fleet Central. Contacte a soporte / HQ."


def _state_path() -> Path:
    override = os.environ.get("TC_NET_CERT_ACCESS_PATH", "").strip()
    return Path(override) if override else ACCESS_STATE_PATH


def get_access_state() -> dict:
    """Read local persisted access state. Defaults to enabled=True if never revoked."""
    path = _state_path()
    if not path.is_file():
        return {
            "enabled": True,
            "reason": "",
            "source": "default",
            "updated_at": "",
        }
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {
            "enabled": True,
            "reason": "",
            "source": "default",
            "updated_at": "",
        }
    if not isinstance(loaded, dict):
        return {"enabled": True, "reason": "", "source": "default", "updated_at": ""}
    enabled = bool(loaded.get("enabled", True))
    return {
        "enabled": enabled,
        "reason": "" if enabled else str(loaded.get("reason") or DEFAULT_REASON),
        "source": str(loaded.get("source") or "fleet"),
        "updated_at": str(loaded.get("updated_at") or ""),
    }


def _write_state(payload: dict) -> None:
    path = _state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    try:
        path.chmod(0o644)
    except OSError:
        pass


def require_access_allowed() -> tuple[bool, str]:
    """Return (True, '') if operational work is allowed, else (False, operator_message)."""
    state = get_access_state()
    if state.get("enabled", True):
        return True, ""
    reason = str(state.get("reason") or DEFAULT_REASON).strip()
    return False, f"Permisos de trabajo suspendidos por TC-LAB Fleet Central: {reason}"


def _connect_supabase(env_path: Path | None):
    from tc_net_cert.storage.supabase_runs import _settings, _settings_error, config_path as default_env

    path = env_path or default_env()
    if not path.is_file() or _settings_error(path):
        return None
    settings = _settings(path)
    if not settings:
        return None
    try:
        import psycopg
    except ImportError:
        return None
    for target in settings:
        try:
            return psycopg.connect(**target, connect_timeout=8)
        except Exception:
            continue
    return None


def set_access_state(
    *,
    enabled: bool,
    reason: str = "",
    source: str = "fleet",
    sync_cloud: bool = True,
    station_code: str = "",
    tool_number: str = "",
    mac_host: str = "",
    env_path: Path | None = None,
) -> dict:
    """Persist enabled/revoked state locally and optionally update Supabase."""
    flag = bool(enabled)
    clean_reason = "" if flag else (str(reason or "").strip() or DEFAULT_REASON)
    now_iso = datetime.now(timezone.utc).isoformat()
    state = {
        "enabled": flag,
        "reason": clean_reason,
        "source": source,
        "updated_at": now_iso,
    }
    _write_state(state)

    cloud_updated = False
    if sync_cloud:
        conn = _connect_supabase(env_path)
        if conn is not None:
            sc = (station_code or "").strip().upper()
            tn = (tool_number or "").strip().upper()
            mac = (mac_host or "").strip().lower()
            try:
                with conn:
                    with conn.cursor() as cur:
                        if sc and sc not in {"LAB-XX", "LAB-UNKNOWN"}:
                            cur.execute(
                                """
                                update public.lab_stations
                                set is_enabled = %(en)s,
                                    disabled_reason = %(rsn)s,
                                    disabled_at = case when %(en)s then null else now() end
                                where station_code = %(sc)s
                                """,
                                {"en": flag, "rsn": clean_reason, "sc": sc},
                            )
                            cloud_updated = True
                        if tn or mac or (sc and sc not in {"LAB-XX", "LAB-UNKNOWN"}):
                            cur.execute(
                                """
                                update public.lab_tools
                                set is_enabled = %(en)s,
                                    disabled_reason = %(rsn)s,
                                    disabled_at = case when %(en)s then null else now() end
                                where (%(tn)s <> '' and tool_number = %(tn)s)
                                   or (%(mac)s <> '' and lower(mac_host) = %(mac)s)
                                   or (%(sc)s <> '' and station_id = %(sc)s)
                                """,
                                {"en": flag, "rsn": clean_reason, "tn": tn, "mac": mac, "sc": sc},
                            )
                            cloud_updated = True
            except Exception:
                pass
            finally:
                try:
                    conn.close()
                except Exception:
                    pass

    return {**state, "cloud_updated": cloud_updated}


def sync_access_state_from_supabase(
    *,
    station_code: str = "",
    tool_number: str = "",
    mac_host: str = "",
    env_path: Path | None = None,
) -> dict:
    """Pull is_enabled from Supabase lab_stations & lab_tools.

    If offline / DB unreachable, preserves the current local access_state untouched.
    """
    conn = _connect_supabase(env_path)
    if conn is None:
        return {**get_access_state(), "synced": False}

    sc = (station_code or "").strip().upper()
    tn = (tool_number or "").strip().upper()
    mac = (mac_host or "").strip().lower()
    station_enabled: bool | None = None
    station_reason = ""
    tool_enabled: bool | None = None
    tool_reason = ""

    try:
        with conn:
            with conn.cursor() as cur:
                if sc and sc not in {"LAB-XX", "LAB-UNKNOWN"}:
                    try:
                        cur.execute(
                            "select is_enabled, disabled_reason from public.lab_stations where station_code = %(sc)s",
                            {"sc": sc},
                        )
                        row = cur.fetchone()
                        if row is not None:
                            station_enabled = bool(row[0])
                            station_reason = str(row[1] or "").strip()
                    except Exception:
                        conn.rollback()

                if tn or mac or (sc and sc not in {"LAB-XX", "LAB-UNKNOWN"}):
                    try:
                        cur.execute(
                            """
                            select is_enabled, disabled_reason
                            from public.lab_tools
                            where (%(tn)s <> '' and tool_number = %(tn)s)
                               or (%(mac)s <> '' and lower(mac_host) = %(mac)s)
                               or (%(sc)s <> '' and station_id = %(sc)s)
                            order by last_seen desc nulls last
                            limit 1
                            """,
                            {"tn": tn, "mac": mac, "sc": sc},
                        )
                        row = cur.fetchone()
                        if row is not None:
                            tool_enabled = bool(row[0])
                            tool_reason = str(row[1] or "").strip()
                    except Exception:
                        conn.rollback()
    finally:
        try:
            conn.close()
        except Exception:
            pass

    if station_enabled is None and tool_enabled is None:
        return {**get_access_state(), "synced": False}

    effective = (station_enabled is not False) and (tool_enabled is not False)
    reason = ""
    if not effective:
        reason = tool_reason or station_reason or DEFAULT_REASON

    updated = set_access_state(
        enabled=effective,
        reason=reason,
        source="supabase",
        sync_cloud=False,
    )
    return {**updated, "synced": True}
