-- Ampliar kinds permitidos en fleet_commands (G1 gobernanza).
-- Ejecutar en Supabase prod con autorización HQ. Idempotente.

alter table public.fleet_commands drop constraint if exists fleet_commands_kind_check;

alter table public.fleet_commands add constraint fleet_commands_kind_check check (
  kind in (
    'ota_update',
    'lan_autoconfig',
    'diagnostics',
    'identity_inspect',
    'fleet_sync_modules'
  )
);

comment on constraint fleet_commands_kind_check on public.fleet_commands is
  'Lista blanca agente 1.3.9+; sin shell remoto arbitrario';