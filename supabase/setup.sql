-- The Casebook: one shared notebook per team.
-- Run this once in Supabase: SQL Editor, paste everything, Run.
--
-- Each row is one saved thing: a case's text, one mark, or one notes field.
-- The page sends the team code in the x-casebook-team header, and the rules below
-- only let it see and change rows with that same code. Nobody can list other teams.

create table if not exists public.casebook_items (
  team       text        not null check (team ~ '^[a-z0-9_-]{6,40}$'),
  key        text        not null check (char_length(key) <= 200),
  value      jsonb       not null check (octet_length(value::text) <= 200000),
  updated_by text        not null default '' check (char_length(updated_by) <= 40),
  updated_at timestamptz not null default now(),
  primary key (team, key)
);

-- The team code this request was sent with.
create or replace function public.casebook_team() returns text
language sql stable
set search_path = ''
as $$
  select coalesce(current_setting('request.headers', true)::json ->> 'x-casebook-team', '')
$$;

-- The server, not the browser's clock, says when a row was changed.
create or replace function public.casebook_touch() returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.updated_at := now();
  return new;
end
$$;

drop trigger if exists casebook_touch on public.casebook_items;
create trigger casebook_touch before insert or update on public.casebook_items
  for each row execute function public.casebook_touch();

alter table public.casebook_items enable row level security;

drop policy if exists "team reads its rows" on public.casebook_items;
drop policy if exists "team adds rows" on public.casebook_items;
drop policy if exists "team changes its rows" on public.casebook_items;
drop policy if exists "team removes its rows" on public.casebook_items;

create policy "team reads its rows" on public.casebook_items
  for select to anon using (team = public.casebook_team());
create policy "team adds rows" on public.casebook_items
  for insert to anon with check (team = public.casebook_team());
create policy "team changes its rows" on public.casebook_items
  for update to anon using (team = public.casebook_team()) with check (team = public.casebook_team());
create policy "team removes its rows" on public.casebook_items
  for delete to anon using (team = public.casebook_team());

grant select, insert, update, delete on public.casebook_items to anon;
