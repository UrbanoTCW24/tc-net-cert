"""ERP-facing fields for public.ont_runs (TC-ERP reads report_json + kind)."""

from __future__ import annotations

import json
from typing import Any

from tc_net_cert.dut.kind import infer_dut_type

ONT_MEASUREMENT_KEY = "latest"
# Aligns with TC-ERP assessOntRunReportQuality heuristics (stub vs lab-complete).
ERP_MIN_RICH_REPORT_JSON_BYTES = 400


def resolve_erp_kind(record: dict) -> str:
    """Return ``ont`` or ``emta`` for ont_runs.kind."""
    explicit = str(record.get("kind") or "").strip().lower()
    if explicit in {"ont", "emta"}:
        return explicit
    dut = record.get("dut") if isinstance(record.get("dut"), dict) else {}
    if not dut and record.get("report_json"):
        root = record.get("report_json")
        if isinstance(root, dict):
            dut = root.get("dut") if isinstance(root.get("dut"), dict) else {}
    if not dut:
        top = {key: record.get(key) for key in ("model", "device_type", "type")}
        if any(str(top.get(k) or "").strip() for k in top):
            dut = top
    inferred = infer_dut_type(dut or {})
    return inferred if inferred in {"ont", "emta"} else "ont"


def report_json_byte_length(payload: Any) -> int:
    if payload is None:
        return 0
    if isinstance(payload, str):
        return len(payload.encode("utf-8"))
    try:
        return len(json.dumps(payload, ensure_ascii=False).encode("utf-8"))
    except (TypeError, ValueError):
        return 0


def report_json_has_certificate_sheet(payload: Any) -> bool:
    if not isinstance(payload, dict):
        return False
    return isinstance(payload.get("certificate_sheet"), dict)


def should_keep_existing_report_json(*, existing: Any, incoming: Any) -> bool:
    """True when incoming is a stub and existing is lab-complete enough for ERP PDF."""
    if existing is None:
        return False
    if incoming is None:
        return True
    if report_json_has_certificate_sheet(existing) and not report_json_has_certificate_sheet(incoming):
        return True
    existing_len = report_json_byte_length(existing)
    incoming_len = report_json_byte_length(incoming)
    if existing_len >= ERP_MIN_RICH_REPORT_JSON_BYTES and incoming_len < ERP_MIN_RICH_REPORT_JSON_BYTES:
        return True
    return False


def prepare_report_json_for_erp(
    report_json: Any,
    *,
    validation_number: str,
    local_run_id: str,
    station: str,
) -> dict | None:
    if report_json is None:
        return None
    if isinstance(report_json, str):
        try:
            payload = json.loads(report_json)
        except json.JSONDecodeError:
            return None
    elif isinstance(report_json, dict):
        payload = dict(report_json)
    else:
        return None
    if validation_number:
        payload.setdefault("validation_number", validation_number)
    if local_run_id:
        payload.setdefault("run_id", local_run_id)
    if station:
        payload.setdefault("station", station)
    return payload