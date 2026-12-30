"""Cliente HTTPS saliente hacia TC-LAB Fleet Central (Vercel)."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

_REQUEST_RETRIES = 3
_REQUEST_BACKOFF_S = (2.0, 5.0, 10.0)

from tc_net_cert.fleet.agent_register import AGENT_STATE_PATH

DEFAULT_CENTRAL = os.environ.get("FLEET_CENTRAL_URL", "").strip().rstrip("/")


def load_agent_state() -> dict:
    if not AGENT_STATE_PATH.is_file():
        return {}
    try:
        data = json.loads(AGENT_STATE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def central_url() -> str:
    for path in (
        Path(os.environ.get("TC_NET_CERT_SUPABASE", "")),
        Path("/root/.config/tc-net-cert/supabase.env"),
    ):
        if path.is_file():
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.strip().startswith("fleet_central_url="):
                    return line.split("=", 1)[1].strip().rstrip("/")
    return DEFAULT_CENTRAL


def _request(method: str, path: str, token: str, body: dict | None = None) -> dict:
    base = central_url()
    if not base:
        return {"ok": False, "error": "fleet_central_url no configurado"}
    url = f"{base}{path}"
    data = json.dumps(body or {}).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    last_err: dict = {"ok": False, "error": "sin intento"}
    for attempt in range(_REQUEST_RETRIES):
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                return json.loads(resp.read().decode())
        except urllib.error.HTTPError as exc:
            try:
                detail = json.loads(exc.read().decode())
            except Exception:
                detail = {"error": exc.reason or str(exc)}
            last_err = {"ok": False, "http_status": exc.code, **detail}
            if exc.code < 500:
                return last_err
        except Exception as exc:
            last_err = {"ok": False, "error": str(exc)[:200]}
        if attempt + 1 < _REQUEST_RETRIES:
            time.sleep(_REQUEST_BACKOFF_S[min(attempt, len(_REQUEST_BACKOFF_S) - 1)])
    return last_err


def enroll(report: dict) -> dict:
    state = load_agent_state()
    token = str(state.get("agent_token") or "").strip()
    if not token:
        return {"ok": False, "error": "sin agent_token local"}
    payload = {
        "station_code": state.get("station_code") or report.get("station_code"),
        "install_fingerprint": state.get("install_fingerprint") or report.get("install_fingerprint"),
        "tool_number": state.get("tool_number") or report.get("tool_number"),
        "installed_version": report.get("installed_version") or report.get("app_version"),
        "bench_layout": report.get("bench_layout", ""),
        "port_count": report.get("port_count", 0),
        "management_mac": report.get("management_mac", ""),
        "report": report,
    }
    return _request("POST", "/api/agent/enroll", token, payload)


def heartbeat(report: dict) -> dict:
    state = load_agent_state()
    token = str(state.get("agent_token") or "").strip()
    if not token:
        return {"ok": False, "error": "sin agent_token"}
    return _request("POST", "/api/agent/heartbeat", token, {"report": report})


def poll_commands() -> dict:
    state = load_agent_state()
    token = str(state.get("agent_token") or "").strip()
    if not token:
        return {"ok": False, "error": "sin agent_token", "commands": []}
    return _request("GET", "/api/agent/poll", token)


def complete_command(command_id: str, *, ok: bool, result: dict, error: str = "") -> dict:
    state = load_agent_state()
    token = str(state.get("agent_token") or "").strip()
    if not token:
        return {"ok": False, "error": "sin agent_token"}
    return _request(
        "POST",
        "/api/agent/complete",
        token,
        {"command_id": command_id, "ok": ok, "result": result, "error": error[:500]},
    )