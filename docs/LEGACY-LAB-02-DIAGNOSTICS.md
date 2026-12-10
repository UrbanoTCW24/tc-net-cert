# Diagnóstico bridge legacy `LAB-02` (Ubuntu)

Escritor activo que inserta en `ont_runs` con `station='LAB-02'` y `run_id='TC-*'` (sin `LAB-002-NNNN` ni `TOOL-001`). **No desactivar** hasta identificar función y colas pendientes.

## 1. systemd

```bash
systemctl list-units --type=service --all | grep -iE 'tc|lab|ont|cert|net'
systemctl status tc-net-cert-web
ls -la /etc/systemd/system/*tc* /etc/systemd/system/*lab* 2>/dev/null
```

## 2. Cron / timers

```bash
sudo crontab -l
sudo ls -la /etc/cron.* 
systemctl list-timers --all | grep -iE 'tc|lab|ont'
```

## 3. Procesos y puertos

```bash
ps aux | grep -iE 'tc-net|tc_net|cert|ont|lab' | grep -v grep
sudo ss -tlnp | grep -E ':8080|:5432'
```

## 4. Instalaciones Python / paths

```bash
which -a tc-net-cert 2>/dev/null
ls -la /opt/tc-net-cert/venv/bin/tc-net-cert
/opt/tc-net-cert/venv/bin/tc-net-cert version
grep -r "LAB-02" /root/.config/tc-net-cert/ /etc/tc-net-cert/ 2>/dev/null
```

## 5. Trazas recientes hacia Supabase

```bash
sudo journalctl -u tc-net-cert-web --since "2 hours ago" --no-pager | tail -80
sudo grep -r "ont_runs\|save_run\|supabase" /var/log/ 2>/dev/null | tail -20
```

## 6. Correlación en base de datos

```sql
select run_id, station, serial, verdict, tool_number, recorded_at
from public.ont_runs
where station = 'LAB-02'
order by recorded_at desc
limit 15;
```

Si `tool_number` es null y `station='LAB-02'`, no es tc-net-cert v1.3.x aprovisionado como `LAB-002`.

## 7. Segunda estación física

Comprobar hostname y `station` en config:

```bash
hostname
sudo cat /root/.config/tc-net-cert/config.yaml | grep -i station
sudo cat /var/lib/tc-net-cert/tool_identity.json 2>/dev/null | jq .
```

Documentar hallazgos antes de redirigir o apagar el escritor legacy.