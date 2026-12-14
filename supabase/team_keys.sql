-- One OpenAI key per team, for the version on GitHub Pages (on your own computer, run.py uses
-- the key on that computer instead). Someone in the team adds the key once in Settings and the
-- whole team uses it. The key itself is kept encrypted in Supabase Vault; this table only
-- remembers which Vault secret is the team's, and what Settings may show: the last 4 characters,
-- who added it and when. The page can never read the key back: only the casebook-ai Edge
-- Function, with the service role, can call these functions.
-- Run once in the SQL Editor, after setup.sql.

create table if not exists public.casebook_team_keys (
  team text primary key check (team ~ '^[a-z0-9_-]{6,40}$'),
  secret_id uuid not null,
  last4 text not null,
  set_by text not null default '' check (char_length(set_by) <= 40),
  set_at timestamptz not null default now()
);
alter table public.casebook_team_keys enable row level security;   -- no policies: the page cannot read it
revoke all on public.casebook_team_keys from anon, authenticated;

create or replace function public.casebook_key_info(p_team text)
returns json language sql stable security definer set search_path = '' as $$
  select json_build_object('last4', k.last4, 'by', k.set_by, 'at', k.set_at)
  from public.casebook_team_keys k where k.team = p_team;
$$;

create or replace function public.casebook_key_get(p_team text)
returns text language sql stable security definer set search_path = '' as $$
  select s.decrypted_secret from public.casebook_team_keys k
  join vault.decrypted_secrets s on s.id = k.secret_id where k.team = p_team;
$$;

create or replace function public.casebook_key_set(p_team text, p_key text, p_by text)
returns json language plpgsql security definer set search_path = '' as $$
declare
  sid uuid;
  secret_name text := 'casebook-team-key-' || p_team;
begin
  if p_team !~ '^[a-z0-9_-]{6,40}$' then raise exception 'bad team code'; end if;
  if char_length(coalesce(p_key, '')) not between 20 and 400 then raise exception 'bad key'; end if;
  select k.secret_id into sid from public.casebook_team_keys k where k.team = p_team;
  if sid is null then
    select s.id into sid from vault.secrets s where s.name = secret_name;
  end if;
  if sid is null then
    sid := vault.create_secret(p_key, secret_name, 'OpenAI key of Casebook team ' || p_team);
  else
    perform vault.update_secret(sid, p_key);
  end if;
  insert into public.casebook_team_keys (team, secret_id, last4, set_by)
  values (p_team, sid, right(p_key, 4), left(coalesce(p_by, ''), 40))
  on conflict (team) do update
    set secret_id = excluded.secret_id, last4 = excluded.last4, set_by = excluded.set_by, set_at = now();
  return public.casebook_key_info(p_team);
end;
$$;

create or replace function public.casebook_key_clear(p_team text)
returns void language plpgsql security definer set search_path = '' as $$
begin
  delete from vault.secrets s where s.id in (select k.secret_id from public.casebook_team_keys k where k.team = p_team);
  delete from public.casebook_team_keys k where k.team = p_team;
end;
$$;

revoke all on function public.casebook_key_info(text), public.casebook_key_get(text),
  public.casebook_key_set(text, text, text), public.casebook_key_clear(text) from public, anon, authenticated;
grant execute on function public.casebook_key_info(text), public.casebook_key_get(text),
  public.casebook_key_set(text, text, text), public.casebook_key_clear(text) to service_role;
