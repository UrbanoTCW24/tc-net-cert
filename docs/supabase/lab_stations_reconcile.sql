-- Conciliación LAB-STATIONS-001 (solo lectura + plantillas con GO explícito).
-- NO ejecutar bloques DML sin respaldo y autorización HQ.
-- LAB-02 (legacy) ≠ LAB-002 (tc-net-cert). No fusionar station_id distintos.

-- A) Inventario: estaciones en lab_tools sin fila en lab_stations
select distinct t.station_id, count(*) as tools
from public.lab_tools t
where t.station_id ~ '^LAB-[0-9]{3}$'
  and not exists (
    select 1 from public.lab_stations s where s.station_code = t.station_id
  )
group by t.station_id
order by t.station_id;

-- B) Estaciones con corridas ont_runs (formato validación) sin lab_stations
select distinct o.station, count(*) as runs
from public.ont_runs o
where o.station ~ '^LAB-[0-9]{3}$'
  and o.run_id ~ '^LAB-[0-9]{3}-[0-9]{4}$'
  and not exists (
    select 1 from public.lab_stations s where s.station_code = o.station
  )
group by o.station
order by o.station;

-- C) Legacy bridge (no registrar como LAB-NNN aprovisionado)
select station, count(*) as legacy_rows
from public.ont_runs
where station in ('LAB-02', 'LAB-2')
   or (station = 'LAB-02' and run_id like 'TC-%')
group by station;

-- D) Duplicados fingerprint (debe estar vacío)
select install_fingerprint, count(*) from public.lab_stations
group by install_fingerprint having count(*) > 1;

-- E) Secuencia vs máximo código (post lab_stations.sql)
select
  (select coalesce(max((regexp_match(station_code, '^LAB-([0-9]+)$'))[1]::int), 0) from public.lab_stations) as max_code,
  (select last_value from public.lab_station_number_seq) as seq_last;

-- F) PLANTILLA DML — NO EJECUTAR sin fingerprint real de cada PC
-- Las estaciones deben auto-registrarse vía register_lab_station al arrancar el panel.
-- Si se requiere fila placeholder solo para reservar código ya usado en lab_tools:
/*
insert into public.lab_stations (
  station_code, install_fingerprint, hostname, country_code, app_version, bench_layout
) values (
  'LAB-002',
  'MIGRATION-RESERVED-LAB-002-' || gen_random_uuid()::text,
  'reserved-pending-fingerprint',
  'GT', '', ''
) on conflict (station_code) do nothing;
-- Luego la PC real con fingerprint propio debe llamar register_lab_station;
-- si el código ya existe sin su fingerprint, escalar a HQ (no sobrescribir).
*/