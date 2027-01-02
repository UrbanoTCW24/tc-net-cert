"""Unit tests for the modular DUT scraper plugin registry."""

from __future__ import annotations

import pytest

from tc_net_cert.dut.registry import (
    ScraperPlugin,
    clear_scrapers,
    list_scrapers,
    match_scraper,
    register_scraper,
    unregister_scraper,
)


@pytest.fixture(autouse=True)
def _clean_registry():
    clear_scrapers()
    yield
    clear_scrapers()


def test_register_priority_and_match():
    low = ScraperPlugin(
        name="generic-vendor",
        family="emta",
        portal_kind="vendor-emta",
        matcher=lambda status, ch, home, fp: "myvendor" in home.lower(),
        reader=lambda *a, **kw: {"ok": True, "model": "GENERIC"},
        priority=100,
    )
    high = ScraperPlugin(
        name="specific-vendor-x1",
        family="ont",
        portal_kind="vendor-ont",
        matcher=lambda status, ch, home, fp: "myvendor x1" in home.lower(),
        reader=lambda *a, **kw: {"ok": True, "model": "X1"},
        priority=20,
    )
    register_scraper(low)
    register_scraper(high)

    assert [p.name for p in list_scrapers()] == ["specific-vendor-x1", "generic-vendor"]
    matched = match_scraper(200, "", "<title>MyVendor X1 ONT</title>", {})
    assert matched is not None
    assert matched.name == "specific-vendor-x1"

    matched_fallback = match_scraper(200, "", "<title>MyVendor Cable</title>", {})
    assert matched_fallback is not None
    assert matched_fallback.name == "generic-vendor"

    assert match_scraper(200, "", "<title>Huawei HG8145X6</title>", {}) is None


def test_broken_matcher_does_not_break_other_plugins():
    def bad_matcher(status, ch, home, fp):
        raise RuntimeError("boom")

    register_scraper(
        ScraperPlugin(
            name="broken-plugin",
            family="ont",
            portal_kind="broken",
            matcher=bad_matcher,
            reader=lambda *a, **kw: {"ok": False},
            priority=10,
        )
    )
    register_scraper(
        ScraperPlugin(
            name="healthy-plugin",
            family="emta",
            portal_kind="healthy",
            matcher=lambda status, ch, home, fp: "healthy-modem" in home,
            reader=lambda *a, **kw: {"ok": True, "model": "HM-1"},
            priority=50,
        )
    )
    hit = match_scraper(200, "", "healthy-modem", {})
    assert hit is not None
    assert hit.name == "healthy-plugin"
    unregister_scraper("healthy-plugin")
    assert match_scraper(200, "", "healthy-modem", {}) is None


def test_invalid_family_rejected():
    with pytest.raises(ValueError):
        register_scraper(
            ScraperPlugin(
                name="bad-fam",
                family="dsl",
                portal_kind="dsl",
                matcher=lambda *a: False,
                reader=lambda *a, **kw: {"ok": False},
            )
        )


def test_country_and_client_specificity():
    register_scraper(
        ScraperPlugin(
            name="kaon-global",
            family="emta",
            portal_kind="kaon",
            matcher=lambda st, ch, h, fp: "kaon" in h.lower(),
            reader=lambda *a, **kw: {"ok": True, "scraper": "global"},
            priority=100,
            countries=("*",),
            clients=("*",),
        )
    )
    register_scraper(
        ScraperPlugin(
            name="kaon-dom",
            family="emta",
            portal_kind="kaon-dom",
            matcher=lambda st, ch, h, fp: "kaon" in h.lower(),
            reader=lambda *a, **kw: {"ok": True, "scraper": "dom"},
            priority=100,
            countries=("DOM",),
            clients=("*",),
        )
    )
    register_scraper(
        ScraperPlugin(
            name="kaon-dom-cla",
            family="emta",
            portal_kind="kaon-dom-cla",
            matcher=lambda st, ch, h, fp: "kaon" in h.lower(),
            reader=lambda *a, **kw: {"ok": True, "scraper": "dom-cla"},
            priority=100,
            countries=("DOM",),
            clients=("CLA",),
        )
    )

    assert match_scraper(200, "", "KAON CG-2200", {}, country_code="DOM", client_code="CLA").name == "kaon-dom-cla"
    assert match_scraper(200, "", "KAON CG-2200", {}, country_code="DOM", client_code="TIG").name == "kaon-dom"
    assert match_scraper(200, "", "KAON CG-2200", {}, country_code="GUA", client_code="CLA").name == "kaon-global"
    assert match_scraper(200, "", "OTHER", {}, country_code="GUA", client_code="CLA", preferred_name="kaon-dom-cla").name == "kaon-dom-cla"

