-- LAB-005 cierre operativo (gpvocfptmsskgfpacadl) — ejecutar tras lab_stations.sql (LAB-STATIONS-001).
-- Precondición: respaldo confirmado; TOOL-002 MAC termina en 5f:c6:1c (48:0f:cf:5f:c6:1c).
-- NO toca TOOL-001 / LAB-002. NO reasigna filas históricas de ont_runs (LAB-02 permanece en corridas viejas).

-- 1) Reserva segura de IDs históricos: secuencia >= máximo en lab_stations, lab_tools (LAB-NNN) y ont_runs (LAB-NNN).
--    Fija mínimo 5 para que LAB-005 no sea reasignado a otra PC.
select setval(
    'public.lab_station_number_seq',
    greatest(
        (select coalesce(max((regexp_match(station_code, '^LAB-([0-9]+)$'))[1]::int), 0)
         from public.lab_stations),
        (select coalesce(max((regexp_match(station_id, '^LAB-([0-9]{3})$'))[1]::int), 0)
         from public.lab_tools where station_id ~ '^LAB-[0-9]{3}$'),
        (select coalesce(max((regexp_match(station, '^LAB-([0-9]{3})$'))[1]::int), 0)
         from public.ont_runs where station ~ '^LAB-[0-9]{3}$'),
        (select coalesce(last_value, 1)::int from public.lab_station_number_seq),
        5
    ),
    true
);

-- 2) Regularizar herramienta TOOL-002 → estación LAB-005 (solo si MAC coincide).
update public.lab_tools
set station_id = 'LAB-005',
    last_seen = now()
where tool_number = 'TOOL-002'
  and replace(lower(mac_host), '-', ':') like '%5f:c6:1c';

-- Verificación post-apply (debe devolver 1 fila LAB-005)
select tool_number, station_id, mac_host, installed_version, last_seen
from public.lab_tools
where tool_number in ('TOOL-001', 'TOOL-002')
order by tool_number;

select
  (select coalesce(max((regexp_match(station_code, '^LAB-([0-9]+)$'))[1]::int), 0) from public.lab_stations) as stations_max,
  (select last_value from public.lab_station_number_seq) as seq_last;