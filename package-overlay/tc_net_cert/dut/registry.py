"""Modular plugin registry for DUT portal scrapers (country + client aware).

New modem/ONT models can be added as isolated modules under
``tc_net_cert/dut/scrapers/`` without touching existing Huawei, Broadcom/Kaon,
or Hitron scrapers. Each module calls ``register_scraper(ScraperPlugin(...))``.
"""

from __future__ import annotations

from dataclasses import dataclass
import importlib
import pkgutil
from typing import Callable

MatcherFn = Callable[[int, str, str, dict], bool]
ReaderFn = Callable[..., dict[str, object]]


@dataclass(frozen=True)
class ScraperPlugin:
    """Declarative scraper plugin for a DUT portal family/vendor."""

    name: str
    family: str  # "ont" or "emta"
    portal_kind: str
    matcher: MatcherFn
    reader: ReaderFn
    priority: int = 100
    countries: tuple[str, ...] = ("*",)
    clients: tuple[str, ...] = ("*",)


_REGISTRY: dict[str, ScraperPlugin] = {}
_BUILTINS_LOADED = False


def register_scraper(plugin: ScraperPlugin) -> ScraperPlugin:
    """Register (or replace by name) a scraper plugin."""
    if plugin.family not in {"ont", "emta"}:
        raise ValueError(f"Unsupported scraper family: {plugin.family!r}")
    _REGISTRY[plugin.name] = plugin
    return plugin


def unregister_scraper(name: str) -> None:
    """Remove a scraper plugin by name (useful for isolated tests)."""
    _REGISTRY.pop(name, None)


def clear_scrapers() -> None:
    """Clear all registered custom scrapers (useful for isolated tests)."""
    _REGISTRY.clear()


def load_builtin_scrapers() -> None:
    """Auto-import all modules inside ``tc_net_cert.dut.scrapers`` once."""
    global _BUILTINS_LOADED
    if _BUILTINS_LOADED:
        return
    _BUILTINS_LOADED = True
    try:
        pkg = importlib.import_module("tc_net_cert.dut.scrapers")
    except ImportError:
        return
    pkg_path = getattr(pkg, "__path__", None)
    if not pkg_path:
        return
    for info in pkgutil.iter_modules(pkg_path):
        if info.name.startswith("_"):
            continue
        importlib.import_module(f"tc_net_cert.dut.scrapers.{info.name}")


def list_scrapers() -> list[ScraperPlugin]:
    """Return registered scraper plugins sorted by ascending priority, then name."""
    load_builtin_scrapers()
    return sorted(_REGISTRY.values(), key=lambda p: (p.priority, p.name))


def _scope_specificity(plugin: ScraperPlugin, country_code: str, client_code: str) -> int | None:
    """Return specificity score (0..3) if plugin applies to (country, client), else None."""
    cc = (country_code or "").strip().upper()
    cl = (client_code or "").strip().upper()
    p_countries = {c.strip().upper() for c in (plugin.countries or ("*",))}
    p_clients = {c.strip().upper() for c in (plugin.clients or ("*",))}

    if "*" not in p_countries and (not cc or cc not in p_countries):
        return None
    if "*" not in p_clients and (not cl or cl not in p_clients):
        return None

    score = 0
    if cc and cc in p_countries and "*" not in p_countries:
        score += 2
    if cl and cl in p_clients and "*" not in p_clients:
        score += 1
    return score


def match_scraper(
    status: int,
    challenge: str,
    home: str,
    fingerprint: dict | None = None,
    *,
    country_code: str = "",
    client_code: str = "",
    preferred_name: str = "",
) -> ScraperPlugin | None:
    """Return the best custom scraper matching this probe and (country, client) context."""
    fp = fingerprint if isinstance(fingerprint, dict) else {}
    plugins = list_scrapers()

    if preferred_name:
        target = preferred_name.strip().lower()
        for plugin in plugins:
            if plugin.name.lower() == target:
                return plugin

    candidates: list[tuple[int, int, str, ScraperPlugin]] = []
    for plugin in plugins:
        spec = _scope_specificity(plugin, country_code, client_code)
        if spec is None:
            continue
        try:
            if plugin.matcher(status, challenge or "", home or "", fp):
                candidates.append((-spec, plugin.priority, plugin.name, plugin))
        except Exception:
            continue
    if not candidates:
        return None
    candidates.sort(key=lambda item: (item[0], item[1], item[2]))
    return candidates[0][3]
