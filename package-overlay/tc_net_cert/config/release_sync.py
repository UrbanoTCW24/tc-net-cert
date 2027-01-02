"""Consulta de releases de software (wheel) publicados en Supabase."""

from __future__ import annotations

import json
import re
import threading
import time
from pathlib import Path

from tc_net_cert.version import __version__
from urllib.parse import unquote, urlparse

OFFER_CACHE = Path("/var/lib/tc-net-cert/update_offer.json")
_WHEEL_SUFFIX = "-py3-none-any.whl"
_LAB_RELEASES_SCHEMA_CACHE = Path("/var/lib/tc-net-cert/lab_releases_schema.json")
_DEFAULT_CHANNEL = "lab"
# HQ edita release/fleet-manifest.json en GitHub; las estaciones leen esta URL (override en supabase.env).
DEFAULT_FLEET_MANIFEST_URL = (
    "https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/main/release/fleet-manifest.json"
)
DEFAULT_PILOT_MANIFEST_URL = (
    "https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/release/fleet-manifest.pilot.json"
)


def _parse_env(path: Path) -> dict[str, str]:
    fields: dict[str, str] = {}
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return fields
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        fields[key.strip()] = value.strip()
    return fields


def _version_tuple(version: str) -> tuple[int, ...]:
    token = (version or "0").strip().split("-")[0]
    parts = [int(piece) for piece in re.findall(r"\d+", token)]
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:3])


def version_newer(remote: str, current: str) -> bool:
    return _version_tuple(remote) > _version_tuple(current)


def expected_wheel_basename(version: str) -> str:
    ver = (version or "").strip()
    return f"tc_net_cert-{ver}{_WHEEL_SUFFIX}" if ver else ""


def validate_wheel_artifact(*, url: str, version: str) -> str:
    """Return empty if URL/version match the canonical wheel name; else operator-facing error."""
    raw_url = (url or "").strip()
    ver = (version or "").strip()
    if not raw_url or not ver:
        return "Falta URL o versión del manifiesto."
    if not raw_url.startswith("https://"):
        return "Solo se permiten URLs HTTPS para el wheel."
    path = unquote(urlparse(raw_url).path or "")
    basename = path.rsplit("/", 1)[-1]
    expected = expected_wheel_basename(ver)
    if basename != expected:
        return f"Nombre de wheel inválido: se esperaba {expected}, la URL termina en {basename!r}."
    if not basename.startswith("tc_net_cert-") or not basename.endswith(_WHEEL_SUFFIX):
        return f"Wheel no reconocido: {basename}"
    return ""


def read_cached_offer() -> dict:
    if not OFFER_CACHE.is_file():
        return {}
    try:
        loaded = json.loads(OFFER_CACHE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return loaded if isinstance(loaded, dict) else {}


def write_cached_offer(offer: dict) -> None:
    OFFER_CACHE.parent.mkdir(parents=True, exist_ok=True)
    OFFER_CACHE.write_text(json.dumps(offer, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    try:
        OFFER_CACHE.chmod(0o644)
    except OSError:
        pass


def _manifest_to_offer(loaded: dict) -> dict:
    if not isinstance(loaded, dict):
        return {}
    remote_ver = str(loaded.get("version") or "").strip()
    url = str(loaded.get("url") or loaded.get("whl_url") or "").strip()
    if not remote_ver or not url:
        return {}
    note = str(loaded.get("note") or "").strip()
    payload = {
        "version": remote_ver,
        "url": url,
        "sha256": str(loaded.get("sha256") or "").strip(),
        "mandatory": bool(loaded.get("mandatory")),
        "channel": str(loaded.get("channel") or _DEFAULT_CHANNEL),
    }
    if note:
        payload["note"] = note
    wheel_err = validate_wheel_artifact(url=url, version=remote_ver)
    if wheel_err:
        return {}
    return payload


def _fetch_manifest_url(fields: dict[str, str]) -> dict:
    candidates: list[str] = []
    custom = (fields.get("release_manifest_url") or fields.get("update_manifest_url") or "").strip()
    if custom.startswith("https://"):
        candidates.append(custom)
    for fallback in (DEFAULT_FLEET_MANIFEST_URL, DEFAULT_PILOT_MANIFEST_URL):
        if fallback not in candidates:
            candidates.append(fallback)
    try:
        import requests
    except ImportError:
        return {}
    stamp = int(time.time())
    headers = {"Cache-Control": "no-cache", "Pragma": "no-cache"}
    best_offer: dict = {}
    has_custom = custom.startswith("https://")
    for idx, base in enumerate(candidates):
        found: dict = {}
        for url in (f"{base}?t={stamp}", base):
            try:
                response = requests.get(url, timeout=12, headers=headers)
                if response.status_code != 200:
                    continue
                offer = _manifest_to_offer(response.json())
                if offer:
                    found = offer
                    break
            except Exception:
                continue
        if not found:
            continue
        if has_custom and idx == 0:
            return found
        if not best_offer or version_newer(str(found.get("version") or ""), str(best_offer.get("version") or "")):
            best_offer = found
    return best_offer


_lab_releases_available: bool | None = None


def _read_lab_releases_schema_disk() -> bool | None:
    if not _LAB_RELEASES_SCHEMA_CACHE.is_file():
        return None
    try:
        loaded = json.loads(_LAB_RELEASES_SCHEMA_CACHE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(loaded, dict):
        return None
    if loaded.get("lab_releases") is False:
        return False
    if loaded.get("lab_releases") is True:
        return True
    return None


def _write_lab_releases_schema_disk(available: bool) -> None:
    try:
        _LAB_RELEASES_SCHEMA_CACHE.parent.mkdir(parents=True, exist_ok=True)
        _LAB_RELEASES_SCHEMA_CACHE.write_text(
            json.dumps({"lab_releases": available}, indent=2) + "\n",
            encoding="utf-8",
        )
    except OSError:
        pass


def _reset_release_schema_cache() -> None:
    global _lab_releases_available
    _lab_releases_available = None


def _fetch_from_database(env_path: Path, channel: str) -> dict:
    global _lab_releases_available
    if _lab_releases_available is None:
        _lab_releases_available = _read_lab_releases_schema_disk()
    if _lab_releases_available is False:
        return {}
    from tc_net_cert.storage.supabase_runs import _settings, _settings_error

    if _settings_error(env_path):
        return {}
    settings = _settings(env_path)
    if not settings:
        return {}
    try:
        import psycopg
    except ImportError:
        return {}
    statement = """
        select version, whl_url, sha256, mandatory, channel
        from public.lab_releases
        where channel = %(channel)s and is_active = true
        order by updated_at desc
        limit 1
    """
    for target in settings:
        try:
            with psycopg.connect(**target, connect_timeout=8) as connection:
                with connection.cursor() as cursor:
                    if _lab_releases_available is None:
                        cursor.execute("select to_regclass('public.lab_releases')")
                        row_reg = cursor.fetchone()
                        if not row_reg or not row_reg[0]:
                            _lab_releases_available = False
                            _write_lab_releases_schema_disk(False)
                            return {}
                        _lab_releases_available = True
                        _write_lab_releases_schema_disk(True)
                    cursor.execute(statement, {"channel": channel})
                    row = cursor.fetchone()
                    if not row:
                        return {}
                    version, whl_url, sha256, mandatory, channel_name = row
            url = str(whl_url or "").strip()
            if not url:
                return {}
            return {
                "version": str(version or ""),
                "url": url,
                "sha256": str(sha256 or ""),
                "mandatory": bool(mandatory),
                "channel": str(channel_name or channel),
                "source": "supabase",
            }
        except Exception:
            continue
    return {}


_OFFER_SYNC_CACHE: tuple[float, dict] | None = None
_OFFER_SYNC_MIN_INTERVAL_S = 45.0


def sync_release_offer(
    *,
    env_path: Path,
    channel: str = _DEFAULT_CHANNEL,
    current_version: str = "",
    force: bool = False,
) -> dict:
    """Pull remoto y actualiza caché local si hay URL válida."""
    global _OFFER_SYNC_CACHE
    now = time.monotonic()
    if not force and _OFFER_SYNC_CACHE is not None:
        cached_at, cached = _OFFER_SYNC_CACHE
        if now - cached_at < _OFFER_SYNC_MIN_INTERVAL_S:
            return dict(cached)
    current = current_version or __version__
    fields = _parse_env(env_path)
    offer = _fetch_manifest_url(fields)
    if offer:
        offer.setdefault("channel", channel)
        offer["source"] = "manifest"
    if not offer:
        offer = _fetch_from_database(env_path, channel)
    prior = read_cached_offer()
    if not offer and prior:
        offer = dict(prior)
        offer["source"] = "cache"
    elif not offer:
        result = {
            "ok": False,
            "error": "No hay release publicado (tabla lab_releases o release_manifest_url).",
            "app_version": current,
            "update_pending": False,
        }
        _OFFER_SYNC_CACHE = (now, result)
        return result
    url = str(offer.get("url") or "").strip()
    remote_ver = str(offer.get("version") or "").strip()
    wheel_err = validate_wheel_artifact(url=url, version=remote_ver) if url and remote_ver else ""
    pending = bool(url and remote_ver and not wheel_err and version_newer(remote_ver, current))
    if url and not wheel_err:
        write_cached_offer(offer)
    result = {
        "ok": not wheel_err,
        "app_version": current,
        "latest_version": remote_ver,
        "update_pending": pending,
        "update_version": remote_ver if pending else "",
        "update_url": url if pending else "",
        "update_sha256": str(offer.get("sha256") or "") if pending else "",
        "update_notes": str(offer.get("note") or "") if pending else "",
        "update_mandatory": bool(offer.get("mandatory")) if pending else False,
        "update_channel": str(offer.get("channel") or channel),
        "source": offer.get("source") or "unknown",
        "error": wheel_err,
    }
    _OFFER_SYNC_CACHE = (now, result)
    return result


def effective_update_status(*, current_version: str = "") -> dict:
    current = current_version or __version__
    offer = read_cached_offer()
    url = str(offer.get("url") or "").strip()
    remote_ver = str(offer.get("version") or "").strip()
    pending = bool(url and remote_ver and version_newer(remote_ver, current))
    return {
        "update_pending": pending,
        "update_version": remote_ver if pending else "",
        "update_url": url if pending else "",
        "update_sha256": str(offer.get("sha256") or "") if pending else "",
        "update_notes": str(offer.get("note") or "") if pending else "",
        "update_mandatory": bool(offer.get("mandatory")) if pending else False,
        "update_channel": str(offer.get("channel") or _DEFAULT_CHANNEL),
        "offer_source": offer.get("source") or ("cache" if offer else "none"),
    }


def resolve_update_url() -> str:
    offer = read_cached_offer()
    return str(offer.get("url") or "").strip()


_release_lock = threading.Lock()
_release_started = False


def check_release_background(env_path: Path) -> None:
    global _release_started

    def _run() -> None:
        try:
            sync_release_offer(env_path=env_path)
        except Exception:
            pass

    with _release_lock:
        if _release_started:
            return
        _release_started = True
    threading.Thread(target=_run, name="tc-release-sync", daemon=True).start()
