-- TC-LAB central fleet management (cola OTA / diagnóstico / LAN).
-- Mismo proyecto Supabase que lab_stations / lab_tools. NO ejecutar en prod sin GO HQ.

create table if not exists public.fleet_station_agents (
    station_code text primary key references public.lab_stations (station_code) on delete cascade,
    install_fingerprint text not null,
    token_hash text not null,
    tool_number text not null default '',
    enrolled_at timestamptz not null default now(),
    revoked_at timestamptz,
    last_heartbeat_at timestamptz,
    online boolean not null default false,
    installed_version text not null default '',
    target_version text not null default '',
    bench_layout text not null default '',
    port_count int not null default 0,
    management_mac text not null default '',
    last_report jsonb not null default '{}'::jsonb,
    constraint fleet_agents_fp_uq unique (install_fingerprint)
);

create table if not exists public.fleet_commands (
    id uuid primary key default gen_random_uuid(),
    station_code text not null references public.lab_stations (station_code) on delete cascade,
    kind text not null check (
        kind in (
            'ota_update',
            'lan_autoconfig',
            'diagnostics',
            'identity_inspect',
            'fleet_sync_modules'
        )
    ),
    payload jsonb not null default '{}'::jsonb,
    idempotency_key text not null,
    status text not null default 'pending' check (
        status in ('pending', 'leased', 'completed', 'failed', 'cancelled', 'deferred')
    ),
    lease_until timestamptz,
    result jsonb not null default '{}'::jsonb,
    error_message text not null default '',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    created_by text not null default '',
    unique (station_code, idempotency_key)
);

create index if not exists fleet_commands_pending_idx
    on public.fleet_commands (station_code, status, created_at)
    where status in ('pending', 'deferred');

create table if not exists public.fleet_admin_audit (
    id bigserial primary key,
    at timestamptz not null default now(),
    actor text not null default '',
    action text not null,
    station_code text not null default '',
    detail jsonb not null default '{}'::jsonb
);

alter table public.fleet_station_agents enable row level security;
alter table public.fleet_commands enable row level security;
alter table public.fleet_admin_audit enable row level security;

-- Sin políticas para anon/authenticated: solo service_role / security definer RPC.

create or replace function public.fleet_touch_updated_at()
returns trigger language plpgsql as $$
begin
    new.updated_at := now();
    return new;
end;
$$;

drop trigger if exists fleet_commands_updated on public.fleet_commands;
create trigger fleet_commands_updated
    before update on public.fleet_commands
    for each row execute function public.fleet_touch_updated_at();

comment on table public.fleet_station_agents is
  'Agente HTTPS saliente por estación; token_hash = sha256(agent_token).';
comment on table public.fleet_commands is
  'Cola idempotente; el agente ejecuta solo kind permitidos (sin shell arbitrario).';