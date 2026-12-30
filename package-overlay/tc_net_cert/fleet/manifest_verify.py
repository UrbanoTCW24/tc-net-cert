"""Verificación de manifiesto OTA (HTTPS GitHub / raw)."""

from __future__ import annotations

import hashlib
import json
import re
import urllib.request
from urllib.parse import unquote, urlparse

_ALLOWED_PREFIXES = (
    "https://github.com/",
    "https://raw.githubusercontent.com/",
    "https://objects.githubusercontent.com/",
)

_WHEEL_RE = re.compile(r"^tc_net_cert-\d+\.\d+\.\d+-py3-none-any\.whl$")


def fetch_manifest(url: str) -> dict:
    raw = (url or "").strip()
    if not raw.startswith("https://"):
        raise ValueError("manifiesto debe ser HTTPS")
    if not any(raw.startswith(p) for p in _ALLOWED_PREFIXES):
        raise ValueError("origen de manifiesto no permitido")
    req = urllib.request.Request(raw, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode())
    if not isinstance(data, dict):
        raise ValueError("manifiesto inválido")
    return data


def verify_offer(offer: dict) -> tuple[str, str, str]:
    ver = str(offer.get("version") or "").strip()
    whl_url = str(offer.get("url") or "").strip()
    sha = str(offer.get("sha256") or "").strip().lower()
    if not ver or not whl_url or len(sha) != 64:
        raise ValueError("manifiesto incompleto")
    path = unquote(urlparse(whl_url).path or "")
    name = path.rsplit("/", 1)[-1]
    if not _WHEEL_RE.match(name):
        raise ValueError(f"wheel no permitido: {name}")
    expected = f"tc_net_cert-{ver}-py3-none-any.whl"
    if name != expected:
        raise ValueError(f"versión/url no coinciden: {name} vs {expected}")
    if not whl_url.startswith("https://"):
        raise ValueError("URL wheel debe ser HTTPS")
    return ver, whl_url, sha


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fp:
        for chunk in iter(lambda: fp.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()