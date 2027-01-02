# DUT Scraper Plugins (`tc_net_cert.dut.scrapers`)

Para agregar soporte a un nuevo modelo/fabricante **sin tocar** los scrapers
existentes (`huawei.py`, `broadcom.py`, `hitron.py`):

1. Crea un archivo nuevo en esta carpeta, por ejemplo `zte_f670l.py`:
   ```python
   from tc_net_cert.dut.registry import ScraperPlugin, register_scraper

   def _matches(status: int, challenge: str, home: str, fingerprint: dict) -> bool:
       return "f670l" in (home or "").lower()

   def _read(host: str, username: str, password: str, *, source: str = "", device: str = "", **kwargs) -> dict:
       return {
           "ok": True,
           "family": "ont",
           "brand": "ZTE",
           "model": "F670L",
           "serial": "...",
           "mac": "...",
       }

   register_scraper(
       ScraperPlugin(
           name="zte-f670l",
           family="ont",
           portal_kind="zte-ont",
           matcher=_matches,
           reader=_read,
           priority=50,
       )
   )
   ```
2. Agrega una prueba en `tests/` usando el HTML real capturado del equipo.
3. Publica una nueva versión `vX.Y.Z` en GitHub Releases y envíala primero a una
   estación piloto desde **TC-LAB Fleet Central** (`ota_update`).
