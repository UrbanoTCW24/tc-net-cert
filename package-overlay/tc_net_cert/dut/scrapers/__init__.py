"""Drop-in DUT scraper plugins.

Any non-underscore ``.py`` module in this package is auto-imported by
``tc_net_cert.dut.registry.load_builtin_scrapers()`` and should call
``register_scraper(ScraperPlugin(...))``.
"""
