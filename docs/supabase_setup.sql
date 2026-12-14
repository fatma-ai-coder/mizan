-- Run this once in Supabase: SQL Editor -> New query -> paste -> Run.
-- It creates the "notebook" where Mizan writes what visitors do.

create table if not exists events (
  id       bigserial primary key,
  ts       timestamptz not null default now(),
  visitor  text not null,      -- random id, not a name
  event    text not null,      -- visit, question, scam_check, month, zakat_balance, zakat_gold, feedback, error
  details  jsonb               -- small extras: which tool, safe/scam, etc. Never SMS text.
);

-- Lock it: the public app may only ADD rows. Nobody can read them with the public key.
alter table events enable row level security;
create policy "app can insert" on events for insert to anon with check (true);

-- New Supabase projects do not give the public key any table rights by default.
-- Allow ADD only (no read, no update, no delete):
grant insert on table public.events to anon;
grant usage on sequence public.events_id_seq to anon;
