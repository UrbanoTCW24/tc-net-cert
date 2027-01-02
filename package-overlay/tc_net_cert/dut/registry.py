"""Modular plugin registry for DUT portal scrapers.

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


def match_scraper(
    status: int,
    challenge: str,
    home: str,
    fingerprint: dict | None = None,
) -> ScraperPlugin | None:
    """Return the highest-priority custom scraper matching this portal probe, or None."""
    fp = fingerprint if isinstance(fingerprint, dict) else {}
    for plugin in list_scrapers():
        try:
            if plugin.matcher(status, challenge or "", home or "", fp):
                return plugin
        except Exception:
            continue
    return None
