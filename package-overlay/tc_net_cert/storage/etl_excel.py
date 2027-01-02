"""Pure-stdlib OOXML (.xlsx) ETL report exporter for TC-NET-CERT runs.

Generates genuine Excel 2007+ workbooks with zero external dependencies so any
station (fresh or updated) can download date-ranged ETL spreadsheets reliably.
"""

from __future__ import annotations

import io
import re
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_XML_ILLEGAL_RE = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]")


def _clean_text(value: Any) -> str:
    if value is None:
        return ""
    return _XML_ILLEGAL_RE.sub("", str(value))


def _col_letter(idx: int) -> str:
    """1-based column index -> Excel column letters (1->A, 27->AA)."""
    out = []
    n = idx
    while n > 0:
        n, rem = divmod(n - 1, 26)
        out.append(chr(65 + rem))
    return "".join(reversed(out))


def _build_sheet_xml(
    headers: list[str],
    rows: list[list[Any]],
    *,
    col_widths: list[float] | None = None,
    verdict_cols: set[int] | None = None,
    freeze_top: bool = True,
    autofilter: bool = True,
) -> str:
    vcols = verdict_cols or set()
    ncols = max(1, len(headers))
    nrows = len(rows) + 1
    last_col = _col_letter(ncols)

    # Auto-calculate reasonable column widths
    widths = list(col_widths) if col_widths else [max(10.0, len(h) + 3.0) for h in headers]
    if not col_widths:
        for row in rows[:200]:
            for idx, val in enumerate(row[:ncols]):
                ln = len(_clean_text(val)) + 2.5
                if ln > widths[idx]:
                    widths[idx] = min(ln, 38.0)

    parts: list[str] = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
    ]
    if freeze_top:
        parts.append(
            '<sheetViews><sheetView workbookViewId="0">'
            '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
            '</sheetView></sheetViews>'
        )
    parts.append("<cols>")
    for i, w in enumerate(widths, 1):
        parts.append(f'<col min="{i}" max="{i}" width="{w:.1f}" customWidth="1"/>')
    parts.append("</cols>")

    parts.append("<sheetData>")
    # Header row (style 1 = bold white on dark navy)
    parts.append('<row r="1" ht="22" customHeight="1">')
    for c_idx, h in enumerate(headers, 1):
        ref = f"{_col_letter(c_idx)}1"
        parts.append(f'<c r="{ref}" t="inlineStr" s="1"><is><t>{xml_escape(_clean_text(h))}</t></is></c>')
    parts.append("</row>")

    # Data rows
    for r_idx, row in enumerate(rows, 2):
        parts.append(f'<row r="{r_idx}">')
        for c_idx, val in enumerate(row[:ncols], 1):
            ref = f"{_col_letter(c_idx)}{r_idx}"
            if val is None or val == "":
                continue
            style = 0
            if (c_idx - 1) in vcols:
                up = str(val).strip().upper()
                if up == "PASS":
                    style = 2
                elif up == "FAIL":
                    style = 3
            if isinstance(val, bool):
                txt = "SI" if val else "NO"
                parts.append(f'<c r="{ref}" t="inlineStr" s="{style}"><is><t>{txt}</t></is></c>')
            elif isinstance(val, (int, float)):
                parts.append(f'<c r="{ref}" t="n" s="{style}"><v>{val}</v></c>')
            else:
                txt = xml_escape(_clean_text(val))
                parts.append(f'<c r="{ref}" t="inlineStr" s="{style}"><is><t>{txt}</t></is></c>')
        parts.append("</row>")

    parts.append("</sheetData>")
    if autofilter and nrows >= 1:
        parts.append(f'<autoFilter ref="A1:{last_col}{nrows}"/>')
    parts.append("</worksheet>")
    return "".join(parts)


def build_xlsx_workbook(sheets: list[dict[str, Any]]) -> bytes:
    """Build a multi-sheet .xlsx file in memory."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        sheet_ct = "".join(
            f'<Override PartName="/xl/worksheets/sheet{i}.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            for i in range(1, len(sheets) + 1)
        )
        zf.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/styles.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
            f"{sheet_ct}</Types>",
        )
        zf.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            "</Relationships>",
        )
        sheet_defs = "".join(
            f'<sheet name="{xml_escape(_clean_text(s["name"])[:31])}" sheetId="{i}" r:id="rId{i}"/>'
            for i, s in enumerate(sheets, 1)
        )
        zf.writestr(
            "xl/workbook.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            f"<sheets>{sheet_defs}</sheets></workbook>",
        )
        wb_rels = "".join(
            f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>'
            for i in range(1, len(sheets) + 1)
        )
        style_rid = len(sheets) + 1
        zf.writestr(
            "xl/_rels/workbook.xml.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f"{wb_rels}"
            f'<Relationship Id="rId{style_rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
            "</Relationships>",
        )
        # Styles: 0=default, 1=header (navy + white bold), 2=PASS green, 3=FAIL red
        zf.writestr(
            "xl/styles.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<fonts count="4">'
            '<font><sz val="10"/><name val="Calibri"/><color rgb="FF0F172A"/></font>'
            '<font><b/><sz val="10"/><name val="Calibri"/><color rgb="FFFFFFFF"/></font>'
            '<font><b/><sz val="10"/><name val="Calibri"/><color rgb="FF166534"/></font>'
            '<font><b/><sz val="10"/><name val="Calibri"/><color rgb="FF991B1B"/></font>'
            '</fonts>'
            '<fills count="5">'
            '<fill><patternFill patternType="none"/></fill>'
            '<fill><patternFill patternType="gray125"/></fill>'
            '<fill><patternFill patternType="solid"><fgColor rgb="FF1E3A8A"/><bgColor indexed="64"/></patternFill></fill>'
            '<fill><patternFill patternType="solid"><fgColor rgb="FFDCFCE7"/><bgColor indexed="64"/></patternFill></fill>'
            '<fill><patternFill patternType="solid"><fgColor rgb="FFFEE2E2"/><bgColor indexed="64"/></patternFill></fill>'
            '</fills>'
            '<borders count="2">'
            '<border><left/><right/><top/><bottom/><diagonal/></border>'
            '<border><left style="thin"><color rgb="FFE2E8F0"/></left>'
            '<right style="thin"><color rgb="FFE2E8F0"/></right>'
            '<top style="thin"><color rgb="FFE2E8F0"/></top>'
            '<bottom style="thin"><color rgb="FFE2E8F0"/></bottom><diagonal/></border>'
            '</borders>'
            '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            '<cellXfs count="4">'
            '<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0"/>'
            '<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyAlignment="1"><alignment vertical="center"/></xf>'
            '<xf numFmtId="0" fontId="2" fillId="3" borderId="1" xfId="0" applyFont="1" applyFill="1"/>'
            '<xf numFmtId="0" fontId="3" fillId="4" borderId="1" xfId="0" applyFont="1" applyFill="1"/>'
            '</cellXfs>'
            '</styleSheet>',
        )
        for i, s in enumerate(sheets, 1):
            xml = _build_sheet_xml(
                s["headers"],
                s["rows"],
                col_widths=s.get("col_widths"),
                verdict_cols=s.get("verdict_cols"),
                freeze_top=s.get("freeze_top", True),
                autofilter=s.get("autofilter", True),
            )
            zf.writestr(f"xl/worksheets/sheet{i}.xml", xml)
    return buf.getvalue()


def _parse_local_dt(iso_str: str, fallback_utc: str = "") -> datetime | None:
    for raw in (iso_str, fallback_utc):
        text = str(raw or "").strip()
        if not text:
            continue
        try:
            dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
            return dt.astimezone() if dt.tzinfo is not None else dt
        except ValueError:
            continue
    return None


def _num_or_blank(value: Any) -> float | str:
    if isinstance(value, (int, float)):
        return round(float(value), 2)
    try:
        s = str(value or "").strip()
        if not s:
            return ""
        return round(float(s.replace(",", ".")), 2)
    except (TypeError, ValueError):
        return str(value or "").strip()


def _lan_avg_mbps(report: dict | None, scope: str = "") -> float | str:
    if not isinstance(report, dict):
        return ""
    flows = report.get("flows")
    if not isinstance(flows, list):
        return ""
    vals: list[float] = []
    sc = (scope or "").strip().upper()
    for f in flows:
        if not isinstance(f, dict):
            continue
        kind = str(f.get("kind") or "").strip().lower()
        if kind == "wifi":
            continue
        if sc in {"A", "B"}:
            src = str(f.get("source") or "").upper()
            if sc == "A" and src in {"LAN5", "LAN6", "LAN7", "LAN8"}:
                continue
            if sc == "B" and src in {"LAN1", "LAN2", "LAN3", "LAN4"}:
                continue
        val = f.get("mbps_avg")
        if isinstance(val, (int, float)):
            vals.append(float(val))
    return round(sum(vals) / len(vals), 1) if vals else ""


def export_runs_xlsx(
    catalog_rows: list[dict],
    root: Path,
    *,
    read_report_fn,
    find_run_fn,
    report_path_fn,
    station: str = "",
    country_code: str = "",
    client_code: str = "",
    date_from: str = "",
    date_to: str = "",
    tech: str = "ALL",
    query: str = "",
) -> tuple[bytes, str, int]:
    """Filter runs by date range/tech/query and generate an ETL .xlsx workbook."""
    d_from = date_from.strip() if _DATE_RE.fullmatch((date_from or "").strip()) else ""
    d_to = date_to.strip() if _DATE_RE.fullmatch((date_to or "").strip()) else ""
    if d_from and d_to and d_from > d_to:
        d_from, d_to = d_to, d_from

    tech_f = (tech or "ALL").strip().upper()
    q = (query or "").strip().lower()

    etl_headers = [
        "Orden TC",
        "Validacion Cloud",
        "Estacion",
        "Pais",
        "Cliente",
        "Banco",
        "Fecha",
        "Hora",
        "Inicio Local",
        "Resultado",
        "Tecnologia",
        "Marca",
        "Modelo",
        "SN",
        "MAC",
        "Firmware",
        "Hardware",
        "RX Optica (dBm)",
        "TX Optica (dBm)",
        "Voltaje (mV)",
        "Bias (mA)",
        "Temp (C)",
        "LAN Prom (Mbps)",
        "SSID 5 GHz",
        "Wi-Fi 5 GHz (Mbps)",
        "Resultado 5 GHz",
        "SSID 2.4 GHz",
        "Wi-Fi 2.4 GHz (Mbps)",
        "Resultado 2.4 GHz",
        "Resultado Wi-Fi",
        "Estado BD",
        "Reintento",
    ]

    etl_rows: list[list[Any]] = []
    daily_summary: dict[str, dict[str, int]] = {}
    pass_n = 0
    fail_n = 0
    gpon_n = 0
    docsis_n = 0
    wifi_n = 0

    for row in catalog_rows:
        row_tech = str(row.get("technology") or "").upper()
        ws = row.get("wifi_summary") if isinstance(row.get("wifi_summary"), dict) else None
        if tech_f == "GPON" and row_tech != "GPON":
            continue
        if tech_f == "DOCSIS" and row_tech != "DOCSIS":
            continue
        if tech_f == "WIFI" and not ws:
            continue
        if tech_f == "OTHER" and row_tech in {"GPON", "DOCSIS"}:
            continue

        if q:
            hay = " ".join(
                str(row.get(k) or "")
                for k in ("run_id", "serial", "search", "mac", "model", "brand", "validation_number")
            ).lower()
            if q not in hay:
                continue

        dt = _parse_local_dt(str(row.get("started_local_iso") or ""), str(row.get("sort_key") or ""))
        dkey = dt.strftime("%Y-%m-%d") if dt else ""
        hkey = dt.strftime("%H:%M:%S") if dt else ""
        if d_from and (not dkey or dkey < d_from):
            continue
        if d_to and (not dkey or dkey > d_to):
            continue

        run_id = str(row.get("run_id") or "")
        measurement = str(row.get("measurement") or "")
        scope = str(row.get("bench_scope") or "")

        # Load full report.json (cached in server) for optics/firmware/LAN metrics
        report: dict | None = None
        try:
            folder = find_run_fn(root, run_id)
            if folder is not None:
                rpath = report_path_fn(folder, measurement)
                if rpath is not None:
                    report = read_report_fn(rpath)
        except Exception:
            report = None

        dut: dict = {}
        if isinstance(report, dict):
            bduts = report.get("bench_duts") if isinstance(report.get("bench_duts"), dict) else {}
            if scope in {"A", "B"} and isinstance(bduts.get(scope), dict):
                dut = bduts[scope]
            elif isinstance(report.get("dut"), dict):
                dut = report["dut"]

        verdict = str(row.get("verdict") or "").upper()
        if verdict == "PASS":
            pass_n += 1
        elif verdict == "FAIL":
            fail_n += 1
        if row_tech == "GPON":
            gpon_n += 1
        elif row_tech == "DOCSIS":
            docsis_n += 1
        if ws:
            wifi_n += 1

        if dkey:
            ds = daily_summary.setdefault(dkey, {"total": 0, "pass": 0, "fail": 0, "gpon": 0, "docsis": 0, "wifi": 0})
            ds["total"] += 1
            if verdict == "PASS":
                ds["pass"] += 1
            elif verdict == "FAIL":
                ds["fail"] += 1
            if row_tech == "GPON":
                ds["gpon"] += 1
            elif row_tech == "DOCSIS":
                ds["docsis"] += 1
            if ws:
                ds["wifi"] += 1

        rep_station = str((report or {}).get("station") or station or "")
        rep_country = str((report or {}).get("country_code") or country_code or "")
        rep_client = str((report or {}).get("client_code") or client_code or "")
        etl_rows.append(
            [
                run_id,
                str(row.get("validation_number") or ""),
                rep_station,
                rep_country,
                rep_client,
                str(row.get("bench_label") or ""),
                dkey,
                hkey,
                str(row.get("started_at") or ""),
                verdict,
                row_tech or "OTRA",
                str(row.get("brand") or dut.get("brand") or ""),
                str(row.get("model") or dut.get("model") or ""),
                str(row.get("serial") or dut.get("serial") or ""),
                str(row.get("mac") or dut.get("mac") or ""),
                str(dut.get("firmware") or ""),
                str(dut.get("hardware") or ""),
                _num_or_blank(dut.get("optical_rx")),
                _num_or_blank(dut.get("optical_tx")),
                _num_or_blank(dut.get("optical_voltage")),
                _num_or_blank(dut.get("optical_bias")),
                _num_or_blank(dut.get("optical_temperature")),
                _lan_avg_mbps(report, scope),
                str((ws or {}).get("ssid_50") or dut.get("ssid_50") or ""),
                (ws or {}).get("mbps_50") if (ws and ws.get("mbps_50") is not None) else "",
                str((ws or {}).get("verdict_50") or ""),
                str((ws or {}).get("ssid_24") or dut.get("ssid_24") or ""),
                (ws or {}).get("mbps_24") if (ws and ws.get("mbps_24") is not None) else "",
                str((ws or {}).get("verdict_24") or ""),
                str((ws or {}).get("wifi_verdict") or ""),
                str(row.get("cloud_label") or ""),
                bool(row.get("archived")),
            ]
        )

    total = len(etl_rows)
    pass_rate = round((pass_n * 100.0) / total, 1) if total else 0.0
    now_str = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S")
    rango_lbl = (
        f"{d_from} a {d_to}"
        if (d_from and d_to)
        else (f"Desde {d_from}" if d_from else (f"Hasta {d_to}" if d_to else "Todo el historial"))
    )

    summary_rows: list[list[Any]] = [
        ["Laboratorio", station or "LAB", "", "", "", "", "", ""],
        ["Pais / Cliente activo", f"{country_code or '—'} / {client_code or '—'}", "", "", "", "", "", ""],
        ["Rango de fechas", rango_lbl, "", "", "", "", "", ""],
        ["Filtro tecnologia", tech_f, "", "", "", "", "", ""],
        ["Generado el", now_str, "", "", "", "", "", ""],
        ["Total registros ETL", total, "PASS", pass_n, "FAIL", fail_n, "% PASS", pass_rate],
        ["Desglose tecnologias", f"GPON: {gpon_n}", f"DOCSIS: {docsis_n}", f"Con Wi-Fi: {wifi_n}", "", "", "", ""],
        ["", "", "", "", "", "", "", ""],
        ["Fecha", "Total", "PASS", "FAIL", "% PASS", "GPON", "DOCSIS", "Wi-Fi"],
    ]
    for dkey in sorted(daily_summary.keys(), reverse=True):
        ds = daily_summary[dkey]
        pct = round((ds["pass"] * 100.0) / ds["total"], 1) if ds["total"] else 0.0
        summary_rows.append([dkey, ds["total"], ds["pass"], ds["fail"], pct, ds["gpon"], ds["docsis"], ds["wifi"]])

    xlsx_bytes = build_xlsx_workbook(
        [
            {
                "name": "Corridas_ETL",
                "headers": etl_headers,
                "rows": etl_rows,
                "verdict_cols": {9, 25, 28, 29},
                "freeze_top": True,
                "autofilter": True,
            },
            {
                "name": "Resumen_ETL",
                "headers": ["Indicador / Fecha", "Valor / Total", "PASS", "FAIL", "% PASS", "GPON", "DOCSIS", "Wi-Fi"],
                "rows": summary_rows,
                "freeze_top": True,
                "autofilter": False,
            },
        ]
    )

    safe_station = re.sub(r"[^A-Za-z0-9_-]", "", station or "LAB") or "LAB"
    tag_dates = f"{d_from or 'inicio'}_a_{d_to or 'hoy'}"
    tag_tech = tech_f.lower()
    filename = f"TC-LAB-ETL_{safe_station}_{tag_tech}_{tag_dates}.xlsx"
    return xlsx_bytes, filename, total
# tc-wifi-dash-excel-v18
def _wifi_col_value(item: dict, col: str) -> str:
    if col == "run_id":
        return str(item.get("run_id") or "—")
    if col == "bench_label":
        return str(item.get("bench_label") or "—")
    if col == "serial":
        return str(item.get("serial") or "—")
    if col == "model":
        m = str(item.get("model") or "—")
        t = str(item.get("technology") or "").strip()
        return f"{m} ({t})" if t else m
    if col == "ssid_50":
        return str(item.get("ssid_50") or "—")
    if col == "mbps_50":
        v = item.get("mbps_50")
        return f"{v} Mbps" if v is not None else "Sin dato"
    if col == "ssid_24":
        return str(item.get("ssid_24") or "—")
    if col == "mbps_24":
        v = item.get("mbps_24")
        return f"{v} Mbps" if v is not None else "Sin dato"
    if col == "wifi_verdict":
        return str(item.get("wifi_verdict") or "—").upper()
    if col == "started_at":
        return str(item.get("started_at") or "—")
    return str(item.get(col) or "")


def export_wifi_history_xlsx(
    wifi_payload: dict,
    *,
    station: str = "",
    query: str = "",
    verdict: str = "ALL",
    col_filters: dict[str, list[str]] | None = None,
    sort_col: str = "",
    sort_dir: str = "asc",
) -> tuple[bytes, str, int]:
    """Export filtered Wi-Fi History items into a 2-sheet Excel (.xlsx) workbook."""
    items = list(wifi_payload.get("items") or [])
    q = (query or "").strip().lower()
    vf = (verdict or "ALL").strip().upper()
    cfilters = col_filters if isinstance(col_filters, dict) else {}

    filtered: list[dict] = []
    for item in items:
        if vf != "ALL" and str(item.get("wifi_verdict") or "").upper() != vf:
            continue
        if q:
            hay = " ".join(
                str(item.get(k) or "")
                for k in ("run_id", "serial", "search", "model", "brand", "ssid_50", "ssid_24", "bench_label")
            ).lower()
            if q not in hay:
                continue
        skip = False
        for col, allowed in cfilters.items():
            if not isinstance(allowed, list) or not allowed:
                continue
            val = _wifi_col_value(item, col)
            if val not in allowed:
                skip = True
                break
        if not skip:
            filtered.append(item)

    if sort_col:
        rev = str(sort_dir or "asc").lower() == "desc"

        def _skey(it: dict):
            if sort_col in {"mbps_50", "mbps_24"}:
                v = it.get(sort_col)
                return (1, 0.0) if v is None else (0, float(v))
            if sort_col == "started_at":
                return (0, str(it.get("sort_key") or it.get("started_local_iso") or ""))
            return (0, _wifi_col_value(it, sort_col).lower())

        filtered.sort(key=_skey, reverse=rev)

    headers = [
        "Orden TC",
        "Banco",
        "SN",
        "Modelo",
        "Tecnologia",
        "SSID 5.0 GHz",
        "5.0 GHz (Mbps)",
        "Estado 5.0 GHz",
        "SSID 2.4 GHz",
        "2.4 GHz (Mbps)",
        "Estado 2.4 GHz",
        "Resultado Wi-Fi",
        "Observacion",
        "Inicio",
        "Reintento",
    ]
    rows: list[list[Any]] = []
    pass_n = fail_n = skip_n = 0
    v50: list[float] = []
    v24: list[float] = []

    for it in filtered:
        wv = str(it.get("wifi_verdict") or "").upper()
        if wv == "PASS":
            pass_n += 1
        elif wv == "FAIL":
            fail_n += 1
        else:
            skip_n += 1
        if isinstance(it.get("mbps_50"), (int, float)):
            v50.append(float(it["mbps_50"]))
        if isinstance(it.get("mbps_24"), (int, float)):
            v24.append(float(it["mbps_24"]))
        rows.append(
            [
                str(it.get("run_id") or ""),
                str(it.get("bench_label") or ""),
                str(it.get("serial") or ""),
                str(it.get("model") or ""),
                str(it.get("technology") or ""),
                str(it.get("ssid_50") or ""),
                it.get("mbps_50") if it.get("mbps_50") is not None else "",
                str(it.get("verdict_50") or ""),
                str(it.get("ssid_24") or ""),
                it.get("mbps_24") if it.get("mbps_24") is not None else "",
                str(it.get("verdict_24") or ""),
                wv,
                str(it.get("reason") or ""),
                str(it.get("started_at") or ""),
                bool(it.get("archived")),
            ]
        )

    total = len(rows)
    avg50 = round(sum(v50) / len(v50), 1) if v50 else ""
    avg24 = round(sum(v24) / len(v24), 1) if v24 else ""
    pct = round((pass_n * 100.0) / total, 1) if total else 0.0
    now_str = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S")
    summary_rows = [
        ["Laboratorio", station or "LAB"],
        ["Generado el", now_str],
        ["Total pruebas Wi-Fi exportadas", total],
        ["PASS Wi-Fi", pass_n],
        ["FAIL Wi-Fi", fail_n],
        ["Omitidas", skip_n],
        ["% PASS Wi-Fi", pct],
        ["Promedio 5.0 GHz (Mbps)", avg50],
        ["Promedio 2.4 GHz (Mbps)", avg24],
        ["Filtro texto", query or "—"],
        ["Filtro resultado", vf],
        ["Filtros por columna activos", len([k for k, v in cfilters.items() if v])],
    ]

    xlsx_bytes = build_xlsx_workbook(
        [
            {
                "name": "Historial_WiFi",
                "headers": headers,
                "rows": rows,
                "verdict_cols": {7, 10, 11},
                "freeze_top": True,
                "autofilter": True,
            },
            {
                "name": "Resumen_WiFi",
                "headers": ["Indicador", "Valor"],
                "rows": summary_rows,
                "freeze_top": True,
                "autofilter": False,
            },
        ]
    )
    safe_station = re.sub(r"[^A-Za-z0-9_-]", "", station or "LAB") or "LAB"
    stamp = datetime.now().astimezone().strftime("%Y-%m-%d")
    return xlsx_bytes, f"TC-LAB-WiFi_{safe_station}_{stamp}.xlsx", total


def export_dashboard_xlsx(stats_payload: dict, *, station: str = "") -> tuple[bytes, str, int]:
    """Export Dashboard production summary, hourly and daily tables into a 3-sheet .xlsx workbook."""
    k = stats_payload.get("kpis") or {}
    sel_date = str(stats_payload.get("selected_date") or "")
    days = str(stats_payload.get("days") or "14")
    tech = str(stats_payload.get("tech") or "ALL")
    now_str = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S")

    summary_rows = [
        ["Laboratorio", station or "LAB"],
        ["Generado el", now_str],
        ["Fecha seleccionada (por hora)", sel_date],
        ["Rango seleccionado (por dia)", "Ultimos 30 dias con pruebas" if days == "active30" else f"Ultimos {days} dias"],
        ["Filtro tecnologia", tech],
        ["Pruebas del dia", k.get("day_total", 0)],
        ["PASS del dia", k.get("day_pass", 0)],
        ["FAIL del dia", k.get("day_fail", 0)],
        ["% PASS del dia", k.get("day_pass_rate", 0)],
        ["Horas con actividad", k.get("day_active_hours", 0)],
        ["Promedio por hora activa", k.get("day_avg_per_hour", 0)],
        ["Hora pico", f"{k.get('day_peak_hour', '—')} ({k.get('day_peak_count', 0)} pruebas)"],
        ["Pruebas en el periodo", k.get("range_total", 0)],
        ["PASS en el periodo", k.get("range_pass", 0)],
        ["FAIL en el periodo", k.get("range_fail", 0)],
        ["Promedio por dia activo", k.get("range_avg_per_day", 0)],
        ["Acumulado historico", k.get("total_all", 0)],
        ["Historico GPON", k.get("gpon_all", 0)],
        ["Historico DOCSIS", k.get("docsis_all", 0)],
        ["Historico con Wi-Fi", k.get("wifi_all", 0)],
    ]

    hourly_headers = ["Hora", "Total", "PASS", "FAIL", "% PASS", "GPON", "DOCSIS", "Wi-Fi"]
    hourly_rows: list[list[Any]] = []
    for h in (stats_payload.get("hourly") or []):
        tot = int(h.get("total") or 0)
        pas = int(h.get("pass") or 0)
        pct = round((pas * 100.0) / tot, 1) if tot else 0.0
        hr = int(h.get("hour") or 0)
        hourly_rows.append(
            [
                f"{hr:02d}:00 - {hr:02d}:59",
                tot,
                pas,
                int(h.get("fail") or 0),
                pct,
                int(h.get("gpon") or 0),
                int(h.get("docsis") or 0),
                int(h.get("wifi") or 0),
            ]
        )

    daily_headers = ["Fecha", "Total", "PASS", "FAIL", "% PASS", "GPON", "DOCSIS", "Wi-Fi"]
    daily_rows: list[list[Any]] = []
    for d in reversed(list(stats_payload.get("daily") or [])):
        tot = int(d.get("total") or 0)
        pas = int(d.get("pass") or 0)
        pct = round((pas * 100.0) / tot, 1) if tot else 0.0
        daily_rows.append(
            [
                str(d.get("date") or ""),
                tot,
                pas,
                int(d.get("fail") or 0),
                pct,
                int(d.get("gpon") or 0),
                int(d.get("docsis") or 0),
                int(d.get("wifi") or 0),
            ]
        )

    xlsx_bytes = build_xlsx_workbook(
        [
            {
                "name": "Resumen_Dashboard",
                "headers": ["Indicador", "Valor"],
                "rows": summary_rows,
                "freeze_top": True,
                "autofilter": False,
            },
            {
                "name": "Por_Hora",
                "headers": hourly_headers,
                "rows": hourly_rows,
                "freeze_top": True,
                "autofilter": True,
            },
            {
                "name": "Por_Dia",
                "headers": daily_headers,
                "rows": daily_rows,
                "freeze_top": True,
                "autofilter": True,
            },
        ]
    )
    safe_station = re.sub(r"[^A-Za-z0-9_-]", "", station or "LAB") or "LAB"
    return xlsx_bytes, f"TC-LAB-Dashboard_{safe_station}_{sel_date or 'hoy'}.xlsx", int(k.get("range_total") or 0)
