-- Mnemosyne ledger. Lives in its own schema so Supabase's Data API (which exposes
-- `public`) does not serve it; only the FastAPI backend reads and writes here.
create schema mnemosyne;

create table mnemosyne.ledger (
  id bigint generated always as identity primary key,
  case_id text not null,
  filename text not null,
  sha256 text not null,
  actor text not null,
  created_at text not null,          -- text, not timestamptz: this exact string is hashed
  prev_hash text not null unique,    -- unique: the chain cannot fork
  entry_hash text not null unique
);
create index ledger_case_file on mnemosyne.ledger (case_id, filename, id desc);

create table mnemosyne.users (
  username text primary key,
  role text not null check (role in ('analyst', 'auditor')),
  salt text not null,
  pw_hash text not null
);

create function mnemosyne.reject_change() returns trigger
language plpgsql set search_path = '' as $$
begin
  raise exception 'ledger is append-only';
end $$;

create trigger ledger_no_change before update or delete on mnemosyne.ledger
  for each row execute function mnemosyne.reject_change();
create trigger ledger_no_truncate before truncate on mnemosyne.ledger
  for each statement execute function mnemosyne.reject_change();

-- Least-privilege role for the backend. It cannot log in until an operator runs:
--   alter role mnemosyne_app login password '...';
do $$ begin
  if not exists (select from pg_roles where rolname = 'mnemosyne_app') then
    create role mnemosyne_app nologin;
  end if;
end $$;
grant usage on schema mnemosyne to mnemosyne_app;
grant select, insert on mnemosyne.ledger, mnemosyne.users to mnemosyne_app;

alter table mnemosyne.ledger enable row level security;
alter table mnemosyne.users enable row level security;
create policy app_read on mnemosyne.ledger for select to mnemosyne_app using (true);
create policy app_add on mnemosyne.ledger for insert to mnemosyne_app with check (true);
create policy app_read on mnemosyne.users for select to mnemosyne_app using (true);
create policy app_add on mnemosyne.users for insert to mnemosyne_app with check (true);
