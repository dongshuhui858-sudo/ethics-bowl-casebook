-- Team members and the team leader. Run once in the SQL Editor, after setup.sql and team_keys.sql.
--
-- Joining a team gives each browser its own secret member key (only a hash of it is stored here).
-- The page sends that key in the x-casebook-member header, and the rules in setup.sql then only let
-- it see and change its own team's rows. So a member the leader removes loses access at once, even
-- if they still know the team code.
--
-- Whoever creates a team is its leader. The leader can remove members, set how many AI requests
-- each member may make per day, hand the lead to someone else, change the code people join with,
-- close the team to new members, and add or change the team's OpenAI key.
--
-- Teams from before this file have no members yet: they keep working the old way (the team code in
-- the x-casebook-team header) until the first person opens them with the new page. That person
-- becomes the leader, and from then on only member keys work for that team.

create table if not exists public.casebook_teams (
  team       text primary key check (team ~ '^[a-z0-9_-]{6,40}$'),   -- the rows' team column; never changes
  code       text not null unique check (code ~ '^[a-z0-9_-]{6,40}$'), -- what people type to join; the leader can change it
  open       boolean not null default true,                            -- may new people join with the code?
  ai_default int check (ai_default between 0 and 300),                 -- AI requests per member per day; null: no limit
  created_at timestamptz not null default now()
);

create table if not exists public.casebook_members (
  id         uuid primary key default gen_random_uuid(),
  team       text not null references public.casebook_teams (team) on delete cascade,
  token_hash text not null unique,
  name       text not null check (char_length(name) between 1 and 40),
  leader     boolean not null default false,
  ai_limit   int check (ai_limit between 0 and 300),                   -- null: the team's default
  joined_at  timestamptz not null default now(),
  seen_at    timestamptz not null default now()
);
create unique index if not exists casebook_one_leader on public.casebook_members (team) where leader;
create index if not exists casebook_members_team on public.casebook_members (team);

create table if not exists public.casebook_ai_member_usage (
  day    date not null default current_date,
  member uuid not null references public.casebook_members (id) on delete cascade,
  calls  int  not null default 0,
  primary key (day, member)
);

alter table public.casebook_teams enable row level security;            -- no policies: only the functions below
alter table public.casebook_members enable row level security;
alter table public.casebook_ai_member_usage enable row level security;
revoke all on public.casebook_teams, public.casebook_members, public.casebook_ai_member_usage from anon, authenticated;

-- ---------------------------------------------------------------------
-- Who is asking

create or replace function public.casebook_token_hash(p_token text) returns text
language sql immutable set search_path = '' as $$
  select encode(sha256(convert_to(coalesce(p_token, ''), 'UTF8')), 'hex')
$$;

-- The member whose key came with this request (all fields null if none).
create or replace function public.casebook_caller() returns public.casebook_members
language sql stable security definer set search_path = '' as $$
  select m.* from public.casebook_members m
  where m.token_hash = public.casebook_token_hash(current_setting('request.headers', true)::json ->> 'x-casebook-member')
$$;

-- The team whose rows this request may use (setup.sql's rules ask this).
create or replace function public.casebook_team() returns text
language sql stable security definer set search_path = '' as $$
  select coalesce(
    (public.casebook_caller()).team,
    -- a team from before members, while nobody has opened it with the new page yet
    (select h.code from (select current_setting('request.headers', true)::json ->> 'x-casebook-team' as code) h
      where coalesce(h.code, '') <> ''
        and not exists (select 1 from public.casebook_teams t where t.team = h.code or t.code = h.code)),
    '')
$$;

-- Ask once per request, not once per row.
drop policy if exists "team reads its rows" on public.casebook_items;
drop policy if exists "team adds rows" on public.casebook_items;
drop policy if exists "team changes its rows" on public.casebook_items;
drop policy if exists "team removes its rows" on public.casebook_items;
create policy "team reads its rows" on public.casebook_items
  for select to anon using (team = (select public.casebook_team()));
create policy "team adds rows" on public.casebook_items
  for insert to anon with check (team = (select public.casebook_team()));
create policy "team changes its rows" on public.casebook_items
  for update to anon using (team = (select public.casebook_team())) with check (team = (select public.casebook_team()));
create policy "team removes its rows" on public.casebook_items
  for delete to anon using (team = (select public.casebook_team()));

-- Rows say who changed them: a member's own name, not whatever the page claims.
create or replace function public.casebook_touch() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  new.updated_at := now();
  new.updated_by := coalesce((public.casebook_caller()).name, new.updated_by);
  return new;
end
$$;

-- ---------------------------------------------------------------------
-- Joining

-- Before joining: is there a team with this code, and does it take new members?
create or replace function public.casebook_code_info(p_code text) returns json
language sql stable security definer set search_path = '' as $$
  select case
    when exists (select 1 from public.casebook_teams t where t.code = p_code)
      then json_build_object('exists', true, 'open', (select t.open from public.casebook_teams t where t.code = p_code))
    when exists (select 1 from public.casebook_items i where i.team = p_code)
         and not exists (select 1 from public.casebook_teams t where t.team = p_code)
      then json_build_object('exists', true, 'open', true)
    else json_build_object('exists', false, 'open', true)
  end
$$;

-- Join the team with this code, or create it (p_create). The first member of a team leads it.
-- Returns the member key once; the page keeps it, and only its hash is stored.
create or replace function public.casebook_join(p_code text, p_name text, p_create boolean default false)
returns json language plpgsql security definer set search_path = '' as $$
declare
  t public.casebook_teams;
  token text := replace(gen_random_uuid()::text || gen_random_uuid()::text, '-', '');
  nm text := btrim(coalesce(p_name, ''));
  created boolean := false;
  lead boolean;
  mid uuid;
begin
  if coalesce(p_code, '') !~ '^[a-z0-9_-]{6,40}$' then raise exception 'bad_code'; end if;
  if char_length(nm) not between 1 and 40 then raise exception 'bad_name'; end if;
  select * into t from public.casebook_teams x where x.code = p_code;
  if t.team is null then
    if exists (select 1 from public.casebook_items i where i.team = p_code)
       and not exists (select 1 from public.casebook_teams x where x.team = p_code) then
      insert into public.casebook_teams (team, code) values (p_code, p_code) returning * into t;
    elsif p_create then
      insert into public.casebook_teams (team, code)
      values ('team-' || left(replace(gen_random_uuid()::text, '-', ''), 24), p_code) returning * into t;
      created := true;
    else
      return json_build_object('exists', false);
    end if;
  elsif not t.open then
    raise exception 'closed';
  end if;
  lead := not exists (select 1 from public.casebook_members m where m.team = t.team and m.leader);
  insert into public.casebook_members (team, token_hash, name, leader)
  values (t.team, public.casebook_token_hash(token), nm, lead) returning id into mid;
  return json_build_object('exists', true, 'token', token, 'id', mid, 'team', t.team, 'code', t.code,
                           'leader', lead, 'created', created);
end
$$;

-- ---------------------------------------------------------------------
-- Any member

-- This member and their team, or null if the key is not a member's (never was, or was removed).
create or replace function public.casebook_me() returns json
language plpgsql security definer set search_path = '' as $$
declare
  me public.casebook_members := public.casebook_caller();
  t public.casebook_teams;
begin
  if me.id is null then return null; end if;
  select * into t from public.casebook_teams x where x.team = me.team;
  if me.seen_at < now() - interval '5 minutes' then
    update public.casebook_members m set seen_at = now() where m.id = me.id;
  end if;
  return json_build_object('id', me.id, 'name', me.name, 'leader', me.leader, 'team', t.team, 'code', t.code,
    'open', t.open, 'ai_default', t.ai_default,
    'leader_name', (select m.name from public.casebook_members m where m.team = t.team and m.leader),
    'members', (select count(*) from public.casebook_members m where m.team = t.team));
end
$$;

-- Everyone in the team. AI use and limits only for the leader, or for your own row.
create or replace function public.casebook_team_members() returns json
language plpgsql stable security definer set search_path = '' as $$
declare
  me public.casebook_members := public.casebook_caller();
begin
  if me.id is null then return null; end if;
  return coalesce((
    select json_agg(json_build_object(
      'id', m.id, 'name', m.name, 'leader', m.leader, 'you', m.id = me.id,
      'joined', m.joined_at, 'seen', m.seen_at,
      'ai_limit', case when me.leader or m.id = me.id then m.ai_limit end,
      'today', case when me.leader or m.id = me.id then coalesce((select u.calls from public.casebook_ai_member_usage u
                 where u.member = m.id and u.day = current_date), 0) end,
      'month', case when me.leader or m.id = me.id then coalesce((select sum(u.calls) from public.casebook_ai_member_usage u
                 where u.member = m.id and u.day > current_date - 30), 0) end)
      order by m.leader desc, m.joined_at)
    from public.casebook_members m where m.team = me.team), '[]'::json);
end
$$;

create or replace function public.casebook_set_name(p_name text) returns json
language plpgsql security definer set search_path = '' as $$
declare
  me public.casebook_members := public.casebook_caller();
  nm text := btrim(coalesce(p_name, ''));
begin
  if me.id is null then raise exception 'not_member'; end if;
  if char_length(nm) not between 1 and 40 then raise exception 'bad_name'; end if;
  update public.casebook_members m set name = nm where m.id = me.id;
  return public.casebook_me();
end
$$;

-- Leave the team. A leader with teammates hands the lead to someone first.
create or replace function public.casebook_leave() returns void
language plpgsql security definer set search_path = '' as $$
declare
  me public.casebook_members := public.casebook_caller();
begin
  if me.id is null then return; end if;
  if me.leader and exists (select 1 from public.casebook_members m where m.team = me.team and m.id <> me.id) then
    raise exception 'leader_has_team';
  end if;
  delete from public.casebook_members m where m.id = me.id;
end
$$;

-- ---------------------------------------------------------------------
-- The leader only

create or replace function public.casebook_leader() returns public.casebook_members
language plpgsql stable security definer set search_path = '' as $$
declare
  me public.casebook_members := public.casebook_caller();
begin
  if me.id is null or not me.leader then raise exception 'not_leader'; end if;
  return me;
end
$$;

create or replace function public.casebook_remove_member(p_member uuid) returns json
language plpgsql security definer set search_path = '' as $$
declare
  me public.casebook_members := public.casebook_leader();
begin
  if p_member = me.id then raise exception 'not_yourself'; end if;
  delete from public.casebook_members m where m.id = p_member and m.team = me.team;
  if not found then raise exception 'no_member'; end if;
  return public.casebook_team_members();
end
$$;

create or replace function public.casebook_make_leader(p_member uuid) returns json
language plpgsql security definer set search_path = '' as $$
declare
  me public.casebook_members := public.casebook_leader();
begin
  if not exists (select 1 from public.casebook_members m where m.id = p_member and m.team = me.team) then
    raise exception 'no_member';
  end if;
  update public.casebook_members m set leader = false where m.id = me.id;
  update public.casebook_members m set leader = true where m.id = p_member;
  return public.casebook_me();
end
$$;

-- A member's AI requests per day: 0 turns the AI helper off for them, null uses the team's default.
create or replace function public.casebook_set_ai_limit(p_member uuid, p_limit int) returns json
language plpgsql security definer set search_path = '' as $$
declare
  me public.casebook_members := public.casebook_leader();
begin
  if p_limit is not null and p_limit not between 0 and 300 then raise exception 'bad_limit'; end if;
  update public.casebook_members m set ai_limit = p_limit where m.id = p_member and m.team = me.team;
  if not found then raise exception 'no_member'; end if;
  return public.casebook_team_members();
end
$$;

create or replace function public.casebook_set_ai_default(p_limit int) returns json
language plpgsql security definer set search_path = '' as $$
declare
  me public.casebook_members := public.casebook_leader();
begin
  if p_limit is not null and p_limit not between 0 and 300 then raise exception 'bad_limit'; end if;
  update public.casebook_teams t set ai_default = p_limit where t.team = me.team;
  return public.casebook_me();
end
$$;

create or replace function public.casebook_set_open(p_open boolean) returns json
language plpgsql security definer set search_path = '' as $$
declare
  me public.casebook_members := public.casebook_leader();
begin
  update public.casebook_teams t set open = coalesce(p_open, true) where t.team = me.team;
  return public.casebook_me();
end
$$;

-- A new code to join with. Everyone already in the team stays in it; the old code stops working.
create or replace function public.casebook_set_code(p_code text) returns json
language plpgsql security definer set search_path = '' as $$
declare
  me public.casebook_members := public.casebook_leader();
begin
  if coalesce(p_code, '') !~ '^[a-z0-9_-]{6,40}$' then raise exception 'bad_code'; end if;
  if exists (select 1 from public.casebook_teams t where t.code = p_code and t.team <> me.team)
     or (exists (select 1 from public.casebook_items i where i.team = p_code and i.team <> me.team)
         and not exists (select 1 from public.casebook_teams t where t.team = p_code)) then
    raise exception 'code_taken';
  end if;
  update public.casebook_teams t set code = p_code where t.team = me.team;
  return public.casebook_me();
end
$$;

-- ---------------------------------------------------------------------
-- For the AI helper (supabase/functions/casebook-ai) only

create or replace function public.casebook_member_get(p_token text) returns json
language sql stable security definer set search_path = '' as $$
  select json_build_object('id', m.id, 'team', m.team, 'name', m.name, 'leader', m.leader,
                           'limit', coalesce(m.ai_limit, t.ai_default))
  from public.casebook_members m join public.casebook_teams t on t.team = m.team
  where m.token_hash = public.casebook_token_hash(p_token)
$$;

-- True once a team has members, so the old way in (the team code alone) no longer works for it.
create or replace function public.casebook_team_has_members(p_team text) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (select 1 from public.casebook_teams t where t.team = p_team or t.code = p_team)
$$;

-- Take one AI request for a member, if their daily limit and the team's allow it.
create or replace function public.casebook_ai_take(p_team text, p_member uuid, p_member_limit int, p_team_limit int)
returns json language plpgsql security definer set search_path = '' as $$
declare
  mine int;
  ours int;
begin
  select coalesce((select u.calls from public.casebook_ai_member_usage u where u.member = p_member and u.day = current_date), 0)
    into mine;
  select coalesce((select u.calls from public.casebook_ai_usage u where u.team = p_team and u.day = current_date), 0)
    into ours;
  if p_member_limit is not null and mine >= p_member_limit then
    return json_build_object('ok', false, 'why', 'member', 'used', mine, 'limit', p_member_limit);
  end if;
  if ours >= p_team_limit then
    return json_build_object('ok', false, 'why', 'team', 'used', ours, 'limit', p_team_limit);
  end if;
  insert into public.casebook_ai_member_usage as u (day, member, calls) values (current_date, p_member, 1)
  on conflict (day, member) do update set calls = u.calls + 1;
  insert into public.casebook_ai_usage as u (day, team, calls) values (current_date, p_team, 1)
  on conflict (day, team) do update set calls = u.calls + 1;
  return json_build_object('ok', true, 'used', mine + 1, 'limit', p_member_limit);
end
$$;

-- ---------------------------------------------------------------------
-- Who may call what

revoke all on function
  public.casebook_token_hash(text), public.casebook_caller(), public.casebook_leader(),
  public.casebook_member_get(text), public.casebook_team_has_members(text),
  public.casebook_ai_take(text, uuid, int, int)
from public, anon, authenticated;
grant execute on function
  public.casebook_member_get(text), public.casebook_team_has_members(text),
  public.casebook_ai_take(text, uuid, int, int)
to service_role;

revoke all on function
  public.casebook_code_info(text), public.casebook_join(text, text, boolean), public.casebook_me(),
  public.casebook_team_members(), public.casebook_set_name(text), public.casebook_leave(),
  public.casebook_remove_member(uuid), public.casebook_make_leader(uuid), public.casebook_set_ai_limit(uuid, int),
  public.casebook_set_ai_default(int), public.casebook_set_open(boolean), public.casebook_set_code(text)
from public, authenticated;
grant execute on function
  public.casebook_code_info(text), public.casebook_join(text, text, boolean), public.casebook_me(),
  public.casebook_team_members(), public.casebook_set_name(text), public.casebook_leave(),
  public.casebook_remove_member(uuid), public.casebook_make_leader(uuid), public.casebook_set_ai_limit(uuid, int),
  public.casebook_set_ai_default(int), public.casebook_set_open(boolean), public.casebook_set_code(text)
to anon;

-- casebook_touch only runs as a trigger; casebook_team is asked by the rules above, as anon.
revoke all on function public.casebook_touch() from public, anon, authenticated;
revoke all on function public.casebook_team() from public, authenticated;
grant execute on function public.casebook_team() to anon;
