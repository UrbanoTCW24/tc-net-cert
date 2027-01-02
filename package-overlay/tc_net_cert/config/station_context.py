"""Station operational context: country (GUA/DOM/CR) & active client (CLA/TIG/MOV).

Editable from BOTH the local LAB web panel (POST /api/station/context) and
TC-LAB Fleet Central (command 'set_station_context' or Supabase lab_stations).
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path

CONTEXT_PATH = Path("/var/lib/tc-net-cert/station_context.json")

DEFAULT_COUNTRIES = [
    {"country_code": "GUA", "name": "Guatemala", "iso2": "GT"},
    {"country_code": "DOM", "name": "República Dominicana", "iso2": "DO"},
    {"country_code": "CR", "name": "Costa Rica", "iso2": "CR"},
]

DEFAULT_CLIENTS = [
    {"code": "CLA", "name": "CLARO"},
    {"code": "TIG", "name": "TIGO"},
    {"code": "MOV", "name": "MOVISTAR"},
]

DEFAULT_COUNTRY_CLIENTS = {
    "GUA": ["CLA", "TIG", "MOV"],
    "DOM": ["CLA", "TIG", "MOV"],
    "CR": ["CLA", "TIG", "MOV"],
}

_ISO2_TO_CODE = {"GT": "GUA", "DO": "DOM", "CR": "CR"}
_CODE_TO_ISO2 = {"GUA": "GT", "DOM": "DO", "CR": "CR"}


def _context_path() -> Path:
    override = os.environ.get("TC_NET_CERT_CONTEXT_PATH", "").strip()
    return Path(override) if override else CONTEXT_PATH


def normalize_country_code(raw: str, countries: list[dict] | None = None) -> str:
    token = (raw or "").strip().upper()
    if not token:
        return "GUA"
    if token == "*":
        return "*"
    if countries:
        for row in countries:
            cc = str(row.get("country_code") or "").strip().upper()
            iso2 = str(row.get("iso2") or "").strip().upper()
            if token == cc or (iso2 and token == iso2):
                return cc
    return _ISO2_TO_CODE.get(token, token)


def country_to_iso2(country_code: str, countries: list[dict] | None = None) -> str:
    cc = normalize_country_code(country_code, countries)
    if countries:
        for row in countries:
            if str(row.get("country_code") or "").strip().upper() == cc:
                iso2 = str(row.get("iso2") or "").strip().upper()
                if iso2:
                    return iso2
    return _CODE_TO_ISO2.get(cc, cc[:2])


def normalize_client_code(raw: str) -> str:
    token = (raw or "").strip().upper()
    if not token:
        return "CLA"
    return token


def _read_disk() -> dict:
    path = _context_path()
    if not path.is_file():
        return {}
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return loaded if isinstance(loaded, dict) else {}


def _write_disk(payload: dict) -> None:
    path = _context_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    try:
        path.chmod(0o644)
    except OSError:
        pass


def get_station_context() -> dict:
    """Return current station country, active client, and available catalog."""
    disk = _read_disk()
    catalog = disk.get("catalog") if isinstance(disk.get("catalog"), dict) else {}
    countries = catalog.get("countries") if isinstance(catalog.get("countries"), list) and catalog.get("countries") else list(DEFAULT_COUNTRIES)
    clients = catalog.get("clients") if isinstance(catalog.get("clients"), list) and catalog.get("clients") else list(DEFAULT_CLIENTS)
    country_clients = catalog.get("country_clients") if isinstance(catalog.get("country_clients"), dict) and catalog.get("country_clients") else dict(DEFAULT_COUNTRY_CLIENTS)
    scraper_map = catalog.get("scraper_map") if isinstance(catalog.get("scraper_map"), list) else []

    env_country = os.environ.get("TC_NET_CERT_COUNTRY", "").strip()
    env_client = os.environ.get("TC_NET_CERT_CLIENT", "").strip()
    country_code = normalize_country_code(str(disk.get("country_code") or env_country or "GUA"), countries)
    client_code = normalize_client_code(str(disk.get("client_code") or env_client or "CLA"))

    allowed_clients = country_clients.get(country_code) or [c["code"] for c in clients]
    if allowed_clients and client_code not in allowed_clients:
        client_code = allowed_clients[0]

    client_name = next((c["name"] for c in clients if c.get("code") == client_code), client_code)
    country_name = next((c["name"] for c in countries if c.get("country_code") == country_code), country_code)

    return {
        "ok": True,
        "country_code": country_code,
        "country_name": country_name,
        "iso2": country_to_iso2(country_code, countries),
        "client_code": client_code,
        "client_name": client_name,
        "source": str(disk.get("source") or "default"),
        "updated_at": str(disk.get("updated_at") or ""),
        "countries": countries,
        "clients": clients,
        "country_clients": country_clients,
        "scraper_map": scraper_map,
    }


def resolve_assigned_scraper(model: str, *, country_code: str = "", client_code: str = "") -> str:
    """Return assigned scraper_name from synced dut_profiles for (model, country, client), if any."""
    ctx = get_station_context()
    cc = normalize_country_code(country_code or ctx["country_code"], ctx["countries"])
    iso2 = country_to_iso2(cc, ctx["countries"])
    cl = normalize_client_code(client_code or ctx["client_code"])
    target_model = (model or "").strip().upper()
    rows = ctx.get("scraper_map") or []
    best_rank = -1
    best_name = ""
    for row in rows:
        if not isinstance(row, dict):
            continue
        rm = str(row.get("model_id") or "").strip().upper()
        sname = str(row.get("scraper_name") or "").strip()
        if not sname:
            continue
        if rm and rm != "*" and target_model and rm != target_model:
            continue
        if rm and rm != "*" and not target_model:
            continue
        rcc = str(row.get("country_code") or "*").strip().upper()
        rcl = str(row.get("client_code") or "*").strip().upper()
        c_match = rcc in {cc, iso2}
        if rcc != "*" and not c_match:
            continue
        cl_match = rcl == cl
        if rcl != "*" and not cl_match:
            continue
        rank = (4 if rm == target_model else 0) + (2 if c_match else 0) + (1 if cl_match else 0)
        if rank > best_rank:
            best_rank = rank
            best_name = sname
    return best_name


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


def sync_catalog_from_supabase(*, env_path: Path | None = None, station_code: str = "") -> dict:
    """Pull countries, clients, country_clients, scraper assignments, and HQ station overrides."""
    disk = _read_disk()
    conn = _connect_supabase(env_path)
    if conn is None:
        return {**get_station_context(), "cloud_synced": False}

    countries: list[dict] = []
    clients: list[dict] = []
    country_clients: dict[str, list[str]] = {}
    scraper_map: list[dict] = []
    remote_station: dict = {}

    try:
        with conn:
            with conn.cursor() as cur:
                try:
                    cur.execute(
                        "select country_code, name, iso2 from public.lab_countries where active = true order by country_code"
                    )
                    countries = [
                        {"country_code": str(r[0]).upper(), "name": str(r[1]), "iso2": str(r[2]).upper()}
                        for r in cur.fetchall()
                    ]
                except Exception:
                    conn.rollback()

                try:
                    cur.execute("select code, name from public.clients where code <> 'TC-DEFAULT' order by code")
                    clients = [{"code": str(r[0]).upper(), "name": str(r[1])} for r in cur.fetchall()]
                except Exception:
                    conn.rollback()

                try:
                    cur.execute(
                        "select country_code, client_code from public.lab_country_clients where active = true order by country_code, client_code"
                    )
                    for cc, cl in cur.fetchall():
                        country_clients.setdefault(str(cc).upper(), []).append(str(cl).upper())
                except Exception:
                    conn.rollback()

                try:
                    cur.execute(
                        "select model_id, country_code, client_code, scraper_name from public.dut_profiles where coalesce(scraper_name, '') <> ''"
                    )
                    scraper_map = [
                        {
                            "model_id": str(r[0] or ""),
                            "country_code": str(r[1] or "*").upper(),
                            "client_code": str(r[2] or "*").upper(),
                            "scraper_name": str(r[3] or "").strip(),
                        }
                        for r in cur.fetchall()
                    ]
                except Exception:
                    conn.rollback()

                if station_code and station_code.upper() not in {"", "LAB-XX", "LAB-UNKNOWN"}:
                    try:
                        cur.execute(
                            "select country_code, default_client_code, context_updated_at from public.lab_stations where station_code = %(sc)s",
                            {"sc": station_code.upper()},
                        )
                        row = cur.fetchone()
                        if row:
                            remote_station = {
                                "country_code": str(row[0] or "").strip().upper(),
                                "client_code": str(row[1] or "").strip().upper(),
                                "context_updated_at": row[2].isoformat() if row[2] else "",
                            }
                    except Exception:
                        conn.rollback()
    finally:
        try:
            conn.close()
        except Exception:
            pass

    catalog = {
        "countries": countries or list(DEFAULT_COUNTRIES),
        "clients": clients or list(DEFAULT_CLIENTS),
        "country_clients": country_clients or dict(DEFAULT_COUNTRY_CLIENTS),
        "scraper_map": scraper_map,
    }
    disk["catalog"] = catalog

    # Adopt HQ override if lab_stations.context_updated_at is newer than local updated_at
    local_ts = str(disk.get("updated_at") or "")
    remote_ts = str(remote_station.get("context_updated_at") or "")
    if remote_station.get("country_code") and (not local_ts or (remote_ts and remote_ts > local_ts)):
        disk["country_code"] = normalize_country_code(remote_station["country_code"], catalog["countries"])
        if remote_station.get("client_code"):
            disk["client_code"] = normalize_client_code(remote_station["client_code"])
        disk["source"] = "fleet"
        disk["updated_at"] = remote_ts or datetime.now(timezone.utc).isoformat()

    _write_disk(disk)
    return {**get_station_context(), "cloud_synced": True}


def set_station_context(
    *,
    country_code: str = "",
    client_code: str = "",
    source: str = "panel",
    sync_cloud: bool = True,
    station_code: str = "",
    env_path: Path | None = None,
) -> dict:
    """Update active country and/or client locally and optionally sync to Supabase lab_stations."""
    current = get_station_context()
    disk = _read_disk()
    countries = current["countries"]
    clients = current["clients"]
    country_clients = current["country_clients"]

    next_country = normalize_country_code(country_code or current["country_code"], countries)
    allowed = country_clients.get(next_country) or [c["code"] for c in clients]
    next_client = normalize_client_code(client_code or current["client_code"])
    if allowed and next_client not in allowed:
        next_client = allowed[0]

    now_iso = datetime.now(timezone.utc).isoformat()
    disk["country_code"] = next_country
    disk["client_code"] = next_client
    disk["source"] = source
    disk["updated_at"] = now_iso
    if "catalog" not in disk:
        disk["catalog"] = {
            "countries": countries,
            "clients": clients,
            "country_clients": country_clients,
            "scraper_map": current.get("scraper_map") or [],
        }
    _write_disk(disk)

    cloud_updated = False
    if sync_cloud and station_code and station_code.upper() not in {"", "LAB-XX", "LAB-UNKNOWN"}:
        conn = _connect_supabase(env_path)
        if conn is not None:
            try:
                with conn:
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            update public.lab_stations
                            set country_code = %(cc)s,
                                default_client_code = %(cl)s,
                                context_updated_at = now(),
                                last_seen_at = now()
                            where station_code = %(sc)s
                            """,
                            {"cc": next_country, "cl": next_client, "sc": station_code.upper()},
                        )
                        cloud_updated = True
            except Exception:
                pass
            finally:
                try:
                    conn.close()
                except Exception:
                    pass

    # Refresh dut_profiles for the selected country (tries ISO-2 for backward compat)
    try:
        from tc_net_cert.config.remote_sync import sync_profiles
        from tc_net_cert.storage.supabase_runs import config_path as default_env

        sync_profiles(
            country_code=country_to_iso2(next_country, countries),
            station=station_code,
            env_path=env_path or default_env(),
        )
    except Exception:
        pass

    return {**get_station_context(), "cloud_updated": cloud_updated}


def list_scraper_catalog(portals_rows: list[dict] | None = None) -> list[dict]:
    """Return unified scraper catalog (built-in + modular plugins + Supabase assignments)."""
    rows = portals_rows or []
    by_bucket: dict[str, list[str]] = {"huawei-ont": [], "broadcom-emta": [], "hitron-emta": []}
    for r in rows:
        if not isinstance(r, dict):
            continue
        model = str(r.get("model") or "").strip()
        if not model:
            continue
        up = model.upper().replace(" ", "")
        if up.startswith("HG") or up.startswith("HN"):
            if model not in by_bucket["huawei-ont"]:
                by_bucket["huawei-ont"].append(model)
        elif "CGNV" in up or "HITRON" in up:
            if model not in by_bucket["hitron-emta"]:
                by_bucket["hitron-emta"].append(model)
        elif up.startswith("CG") or up == "KAON":
            if model not in by_bucket["broadcom-emta"]:
                by_bucket["broadcom-emta"].append(model)

    for m in ("HG8145X6-10", "HG8245W5-6T"):
        if m not in by_bucket["huawei-ont"]:
            by_bucket["huawei-ont"].append(m)
    for m in ("CG-2200", "CG-3000"):
        if m not in by_bucket["broadcom-emta"]:
            by_bucket["broadcom-emta"].append(m)
    for m in ("CGNV5",):
        if m not in by_bucket["hitron-emta"]:
            by_bucket["hitron-emta"].append(m)

    catalog: list[dict] = [
        {
            "scraper": "huawei-ont",
            "technology": "GPON",
            "family": "ont",
            "brand": "HUAWEI",
            "models": sorted(by_bucket["huawei-ont"]),
            "countries": ["*"],
            "clients": ["*"],
            "source": "Integrado",
            "priority": 100,
        },
        {
            "scraper": "broadcom-emta",
            "technology": "DOCSIS",
            "family": "emta",
            "brand": "KAON / BROADCOM",
            "models": sorted(by_bucket["broadcom-emta"]),
            "countries": ["*"],
            "clients": ["*"],
            "source": "Integrado",
            "priority": 100,
        },
        {
            "scraper": "hitron-emta",
            "technology": "DOCSIS",
            "family": "emta",
            "brand": "HITRON",
            "models": sorted(by_bucket["hitron-emta"]),
            "countries": ["*"],
            "clients": ["*"],
            "source": "Integrado",
            "priority": 100,
        },
    ]

    try:
        from tc_net_cert.dut.registry import list_scrapers

        for plugin in list_scrapers():
            tech = "GPON" if plugin.family == "ont" else "DOCSIS"
            catalog.append(
                {
                    "scraper": plugin.name,
                    "technology": tech,
                    "family": plugin.family,
                    "brand": plugin.portal_kind.upper(),
                    "models": [plugin.portal_kind],
                    "countries": list(plugin.countries or ("*",)),
                    "clients": list(plugin.clients or ("*",)),
                    "source": "Plugin modular",
                    "priority": plugin.priority,
                }
            )
    except Exception:
        pass

    ctx = get_station_context()
    for item in ctx.get("scraper_map") or []:
        if not isinstance(item, dict):
            continue
        model_id = str(item.get("model_id") or "").strip()
        sname = str(item.get("scraper_name") or "").strip()
        if not sname:
            continue
        up = model_id.upper()
        tech = "GPON" if up.startswith("HG") or up.startswith("HN") else "DOCSIS"
        brand = "HUAWEI" if tech == "GPON" else ("HITRON" if "CGNV" in up else "KAON / EMTA")
        catalog.append(
            {
                "scraper": sname,
                "technology": tech,
                "family": "ont" if tech == "GPON" else "emta",
                "brand": brand,
                "models": [model_id or "*"],
                "countries": [str(item.get("country_code") or "*")],
                "clients": [str(item.get("client_code") or "*")],
                "source": "Asignado HQ (Supabase)",
                "priority": 10,
            }
        )

    return catalog


def _infer_model_meta(model: str) -> tuple[str, str, str]:
    """Return (brand, technology, default_scraper) for a single model."""
    up = (model or "").strip().upper().replace(" ", "")
    if up.startswith("HG") or up.startswith("HN") or "HUAWEI" in up:
        return ("HUAWEI", "GPON", "huawei-ont")
    if "CGNV" in up or "HITRON" in up:
        return ("HITRON", "DOCSIS", "hitron-emta")
    if up.startswith("CG") or up == "KAON":
        return ("KAON", "DOCSIS", "broadcom-emta")
    return ("OTRO", "DOCSIS", "broadcom-emta")


def list_scraper_catalog_v14(portals_rows: list[dict] | None = None) -> list[dict]:
    """Return 1-row-per-model scraper catalog (never grouped by brand/scraper)."""
    rows = portals_rows or []
    seen_models: list[str] = []
    for default_m in ("HG8145X6-10", "HG8245W5-6T", "CG-2200", "CG-3000", "CGNV5"):
        seen_models.append(default_m)
    for r in rows:
        if not isinstance(r, dict):
            continue
        m = str(r.get("model") or "").strip()
        if m and m not in seen_models:
            seen_models.append(m)

    ctx = get_station_context()
    scraper_map = ctx.get("scraper_map") or []
    overrides_by_model: dict[str, list[dict]] = {}
    for item in scraper_map:
        if not isinstance(item, dict):
            continue
        m = str(item.get("model_id") or "").strip()
        sname = str(item.get("scraper_name") or "").strip()
        if not m or not sname:
            continue
        overrides_by_model.setdefault(m.upper(), []).append(item)
        if m not in seen_models:
            seen_models.append(m)

    available_scrapers = ["huawei-ont", "broadcom-emta", "hitron-emta"]
    plugin_rows: list[dict] = []
    try:
        from tc_net_cert.dut.registry import list_scrapers

        for plugin in list_scrapers():
            if plugin.name not in available_scrapers:
                available_scrapers.append(plugin.name)
            plugin_rows.append(
                {
                    "model": plugin.portal_kind,
                    "brand": plugin.portal_kind.upper(),
                    "technology": "GPON" if plugin.family == "ont" else "DOCSIS",
                    "family": plugin.family,
                    "scraper": plugin.name,
                    "country_code": (plugin.countries[0] if plugin.countries else "*"),
                    "client_code": (plugin.clients[0] if plugin.clients else "*"),
                    "source": "Plugin modular",
                    "available_scrapers": available_scrapers,
                }
            )
    except Exception:
        pass

    catalog: list[dict] = []
    for model in seen_models:
        brand, tech, default_scraper = _infer_model_meta(model)
        custom_list = overrides_by_model.get(model.upper()) or []
        if custom_list:
            for ov in custom_list:
                sname = str(ov.get("scraper_name") or default_scraper).strip()
                if sname and sname not in available_scrapers:
                    available_scrapers.append(sname)
                catalog.append(
                    {
                        "model": model,
                        "brand": brand,
                        "technology": tech,
                        "family": "ont" if tech == "GPON" else "emta",
                        "scraper": sname or default_scraper,
                        "country_code": str(ov.get("country_code") or "*").upper(),
                        "client_code": str(ov.get("client_code") or "*").upper(),
                        "source": "Asignado HQ (Supabase)",
                        "available_scrapers": available_scrapers,
                    }
                )
        else:
            catalog.append(
                {
                    "model": model,
                    "brand": brand,
                    "technology": tech,
                    "family": "ont" if tech == "GPON" else "emta",
                    "scraper": default_scraper,
                    "country_code": "*",
                    "client_code": "*",
                    "source": "Integrado",
                    "available_scrapers": available_scrapers,
                }
            )

    catalog.extend(plugin_rows)
    return catalog


def save_scraper_assignment(
    *,
    model: str,
    scraper_name: str,
    country_code: str = "*",
    client_code: str = "*",
    env_path: Path | None = None,
) -> dict:
    """Assign a scraper to (model, country_code, client_code) in Supabase & local cache."""
    m = (model or "").strip()
    sname = (scraper_name or "").strip()
    if not m or not sname:
        return {"ok": False, "error": "Indica modelo y scraper."}
    ctx = get_station_context()
    cc_raw = (country_code or "*").strip().upper()
    cc = "*" if cc_raw in {"", "*", "ALL"} else normalize_country_code(cc_raw, ctx["countries"])
    cl_raw = (client_code or "*").strip().upper()
    cl = "*" if cl_raw in {"", "*", "ALL"} else cl_raw

    # Update local cache immediately
    disk = _read_disk()
    cat = disk.setdefault("catalog", {})
    smap = [
        r for r in (cat.get("scraper_map") or [])
        if not (
            isinstance(r, dict)
            and str(r.get("model_id") or "").strip().upper() == m.upper()
            and str(r.get("country_code") or "*").strip().upper() == cc
            and str(r.get("client_code") or "*").strip().upper() == cl
        )
    ]
    smap.append({"model_id": m, "country_code": cc, "client_code": cl, "scraper_name": sname})
    cat["scraper_map"] = smap
    _write_disk(disk)

    cloud_saved = False
    cloud_error = ""
    conn = _connect_supabase(env_path)
    if conn is not None:
        try:
            with conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        insert into public.dut_profiles (model_id, country_code, client_code, scraper_name)
                        values (%(m)s, %(cc)s, %(cl)s, %(sn)s)
                        on conflict (model_id, country_code, client_code) do update
                          set scraper_name = excluded.scraper_name,
                              updated_at = now()
                        """,
                        {"m": m, "cc": cc, "cl": cl, "sn": sname},
                    )
                    cloud_saved = True
        except Exception as exc:
            cloud_error = str(exc)[:140]
        finally:
            try:
                conn.close()
            except Exception:
                pass
    return {
        "ok": True,
        "model": m,
        "country_code": cc,
        "client_code": cl,
        "scraper_name": sname,
        "cloud_saved": cloud_saved,
        "cloud_error": cloud_error,
    }


def update_station_catalog(
    *,
    action: str,
    country_code: str = "",
    country_name: str = "",
    iso2: str = "",
    client_code: str = "",
    client_name: str = "",
    client_codes: list[str] | None = None,
    station_code: str = "",
    env_path: Path | None = None,
) -> dict:
    """Edit countries & clients in Supabase (lab_countries, clients, lab_country_clients) + local cache."""
    act = (action or "").strip().lower()
    disk = _read_disk()
    current = get_station_context()
    countries = list(current["countries"])
    clients = list(current["clients"])
    cc_map = {k: list(v) for k, v in current["country_clients"].items()}
    conn = _connect_supabase(env_path)
    cloud_saved = False

    if act == "set_country_clients":
        cc = normalize_country_code(country_code, countries)
        clean_list = sorted({str(x).strip().upper() for x in (client_codes or []) if str(x).strip()})
        if not clean_list:
            return {"ok": False, "error": "Selecciona al menos un cliente para " + cc + "."}
        cc_map[cc] = clean_list
        if conn is not None:
            try:
                with conn:
                    with conn.cursor() as cur:
                        cur.execute(
                            "update public.lab_country_clients set active = false where country_code = %(cc)s",
                            {"cc": cc},
                        )
                        for cl in clean_list:
                            cur.execute(
                                """
                                insert into public.lab_country_clients (country_code, client_code, active)
                                values (%(cc)s, %(cl)s, true)
                                on conflict (country_code, client_code) do update set active = true
                                """,
                                {"cc": cc, "cl": cl},
                            )
                        cloud_saved = True
            except Exception:
                pass
            finally:
                try:
                    conn.close()
                except Exception:
                    pass
    elif act == "add_client":
        cl = (client_code or "").strip().upper()
        cname = (client_name or "").strip()
        if not cl or not cname:
            return {"ok": False, "error": "Indica código y nombre del cliente (ej. LIB / LIBERTY)."}
        if not any(c["code"] == cl for c in clients):
            clients.append({"code": cl, "name": cname})
            clients.sort(key=lambda x: x["code"])
        else:
            for c in clients:
                if c["code"] == cl:
                    c["name"] = cname
        target_cc = normalize_country_code(country_code, countries) if country_code else ""
        target_countries = [target_cc] if target_cc else [c["country_code"] for c in countries]
        for cc in target_countries:
            lst = cc_map.setdefault(cc, [])
            if cl not in lst:
                lst.append(cl)
                lst.sort()
        if conn is not None:
            try:
                with conn:
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            insert into public.clients (code, name)
                            values (%(cl)s, %(name)s)
                            on conflict (code) do update set name = excluded.name
                            """,
                            {"cl": cl, "name": cname},
                        )
                        for cc in target_countries:
                            cur.execute(
                                """
                                insert into public.lab_country_clients (country_code, client_code, active)
                                values (%(cc)s, %(cl)s, true)
                                on conflict (country_code, client_code) do update set active = true
                                """,
                                {"cc": cc, "cl": cl},
                            )
                        cloud_saved = True
            except Exception:
                pass
            finally:
                try:
                    conn.close()
                except Exception:
                    pass
    elif act == "add_country":
        cc = (country_code or "").strip().upper()
        cname = (country_name or "").strip()
        ciso = (iso2 or cc[:2]).strip().upper()[:2]
        if not cc or not cname or len(ciso) != 2:
            return {"ok": False, "error": "Indica código de país, nombre e ISO-2 (ej. SAL / El Salvador / SV)."}
        if not any(c["country_code"] == cc for c in countries):
            countries.append({"country_code": cc, "name": cname, "iso2": ciso})
            countries.sort(key=lambda x: x["country_code"])
        default_cls = [c["code"] for c in clients] or ["CLA", "TIG", "MOV"]
        cc_map.setdefault(cc, default_cls)
        if conn is not None:
            try:
                with conn:
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            insert into public.lab_countries (country_code, name, iso2, active)
                            values (%(cc)s, %(name)s, %(iso2)s, true)
                            on conflict (country_code) do update
                              set name = excluded.name, iso2 = excluded.iso2, active = true
                            """,
                            {"cc": cc, "name": cname, "iso2": ciso},
                        )
                        for cl in cc_map[cc]:
                            cur.execute(
                                """
                                insert into public.lab_country_clients (country_code, client_code, active)
                                values (%(cc)s, %(cl)s, true)
                                on conflict (country_code, client_code) do update set active = true
                                """,
                                {"cc": cc, "cl": cl},
                            )
                        cloud_saved = True
            except Exception:
                pass
            finally:
                try:
                    conn.close()
                except Exception:
                    pass
    else:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
        return {"ok": False, "error": f"Acción no soportada: {act}"}

    disk["catalog"] = {
        "countries": countries,
        "clients": clients,
        "country_clients": cc_map,
        "scraper_map": current.get("scraper_map") or [],
    }
    _write_disk(disk)
    return {**get_station_context(), "cloud_saved": cloud_saved}
