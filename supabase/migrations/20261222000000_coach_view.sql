-- Achilló coach view: tables, access rules and the functions both sides call.
-- Principles: the coach owns what is prescribed, the patient owns what happened.
-- Program versions and session logs are added to, never edited.

create schema if not exists app;
grant usage on schema app to authenticated;
create extension if not exists pgcrypto with schema extensions;

-- ---------- tables ----------
create table public.coaches (              -- rows are added by hand; signing up never makes anyone a coach
  user_id uuid primary key references auth.users(id) on delete cascade,
  name text not null
);
create table public.clients (
  id uuid primary key default gen_random_uuid(),
  coach_id uuid not null references public.coaches(user_id),
  user_id uuid unique references auth.users(id) on delete set null,   -- set only by claim_invite
  name text not null check (length(name) between 1 and 80),
  goal text not null default '' check (length(goal) <= 300),
  status text not null default 'active' check (status in ('active','paused','ended')),
  next_review date,
  created_at timestamptz not null default now()
);
create index on public.clients(coach_id);
create table public.invites (
  client_id uuid primary key references public.clients(id) on delete cascade,
  code_hash text not null unique,
  expires_at timestamptz not null
);
create table public.exercises (
  id uuid primary key default gen_random_uuid(),
  coach_id uuid not null references public.coaches(user_id),
  data jsonb not null,
  archived boolean not null default false,
  updated_at timestamptz not null default now()
);
create index on public.exercises(coach_id);
create table public.templates (
  id uuid primary key default gen_random_uuid(),
  coach_id uuid not null references public.coaches(user_id),
  name text not null check (length(name) between 1 and 120),
  items jsonb not null default '[]',
  archived boolean not null default false,
  updated_at timestamptz not null default now()
);
create index on public.templates(coach_id);
create table public.program_versions (
  id uuid primary key default gen_random_uuid(),
  client_id uuid not null references public.clients(id) on delete cascade,
  version int not null,
  effective_on date not null,
  body jsonb not null,
  change_note text not null default '',
  created_by uuid not null default auth.uid(),
  created_at timestamptz not null default now(),
  unique (client_id, version)
);
create table public.phases (
  id uuid primary key default gen_random_uuid(),
  client_id uuid not null references public.clients(id) on delete cascade,
  position int not null,
  name text not null,
  criteria text not null default '',
  starts_on date, ends_on date,
  state text not null default 'next' check (state in ('done','now','next'))
);
create index on public.phases(client_id);
create table public.coach_notes (
  id uuid primary key default gen_random_uuid(),
  client_id uuid not null references public.clients(id) on delete cascade,
  body text not null check (length(body) between 1 and 4000),
  created_by uuid not null default auth.uid(),
  created_at timestamptz not null default now()
);
create index on public.coach_notes(client_id);
create table public.session_logs (
  id uuid primary key,                      -- made on the phone, so sending twice can't count twice
  client_id uuid not null references public.clients(id) on delete cascade,
  version_id uuid not null references public.program_versions(id),
  session_id text not null,
  day date not null,
  status text not null check (status in ('complete','partial','skipped','missed')),
  started_at timestamptz, finished_at timestamptz,
  sets jsonb not null default '[]',
  prescribed jsonb not null,                -- copied by the server from the program version
  received_at timestamptz not null default now()
);
create index on public.session_logs(client_id, day);

-- ---------- who is who ----------
create function app.is_coach() returns boolean language sql stable security definer set search_path = '' as
$$ select exists (select 1 from public.coaches where user_id = (select auth.uid())) $$;
create function app.coaches_client(c uuid) returns boolean language sql stable security definer set search_path = '' as
$$ select exists (select 1 from public.clients k join public.coaches h on h.user_id = k.coach_id where k.id = c and k.coach_id = (select auth.uid())) $$;
create function app.is_client(c uuid) returns boolean language sql stable security definer set search_path = '' as
$$ select exists (select 1 from public.clients where id = c and user_id = (select auth.uid()) and status <> 'ended') $$;
revoke all on all functions in schema app from public;
grant execute on all functions in schema app to authenticated;

-- ---------- access rules ----------
do $$ declare t text; begin
  foreach t in array array['coaches','clients','invites','exercises','templates','program_versions','phases','coach_notes','session_logs'] loop
    execute format('alter table public.%I enable row level security', t);
    execute format('revoke all on public.%I from anon, authenticated', t);
  end loop; end $$;

grant select on public.coaches, public.clients, public.exercises, public.templates, public.program_versions, public.phases, public.coach_notes, public.session_logs to authenticated;
-- user_id and coach_id can't be changed by anyone through the API
grant insert (coach_id, name, goal, status, next_review), update (name, goal, status, next_review) on public.clients to authenticated;
grant insert (coach_id, data, archived), update (data, archived, updated_at) on public.exercises to authenticated;
grant insert (coach_id, name, items, archived), update (name, items, archived, updated_at) on public.templates to authenticated;
grant insert (client_id, version, effective_on, body, change_note) on public.program_versions to authenticated;
grant insert (client_id, position, name, criteria, starts_on, ends_on, state), delete on public.phases to authenticated;
grant insert (client_id, body) on public.coach_notes to authenticated;
grant insert (id, client_id, version_id, session_id, day, status, started_at, finished_at, sets) on public.session_logs to authenticated;

create policy own on public.coaches for select to authenticated using (user_id = (select auth.uid()));
create policy coach_read on public.clients for select to authenticated using (app.is_coach() and coach_id = (select auth.uid()));
create policy coach_add on public.clients for insert to authenticated with check (app.is_coach() and coach_id = (select auth.uid()));
create policy coach_edit on public.clients for update to authenticated using (app.is_coach() and coach_id = (select auth.uid())) with check (coach_id = (select auth.uid()));
create policy coach_all on public.exercises for all to authenticated using (app.is_coach() and coach_id = (select auth.uid())) with check (app.is_coach() and coach_id = (select auth.uid()));
create policy coach_all on public.templates for all to authenticated using (app.is_coach() and coach_id = (select auth.uid())) with check (app.is_coach() and coach_id = (select auth.uid()));
create policy coach_read on public.program_versions for select to authenticated using (app.coaches_client(client_id));
create policy coach_add on public.program_versions for insert to authenticated with check (app.coaches_client(client_id));
create policy patient_read on public.program_versions for select to authenticated using (app.is_client(client_id));
create policy coach_all on public.phases for all to authenticated using (app.coaches_client(client_id)) with check (app.coaches_client(client_id));
create policy coach_read on public.coach_notes for select to authenticated using (app.coaches_client(client_id));
create policy coach_add on public.coach_notes for insert to authenticated with check (app.coaches_client(client_id));
create policy coach_read on public.session_logs for select to authenticated using (app.coaches_client(client_id));
create policy patient_read on public.session_logs for select to authenticated using (app.is_client(client_id));
create policy patient_add on public.session_logs for insert to authenticated with check (app.is_client(client_id));

-- ---------- nothing rewrites history ----------
create function app.no_rewrite() returns trigger language plpgsql set search_path = '' as
$$ begin raise exception 'This record can''t be changed after it''s saved' using errcode = '42501'; end $$;
create trigger no_rewrite before update on public.program_versions for each row execute function app.no_rewrite();
create trigger no_rewrite before update on public.session_logs for each row execute function app.no_rewrite();

-- The server, not the phone, writes down what was prescribed.
create function app.fill_log() returns trigger language plpgsql security definer set search_path = '' as $$
declare s jsonb; x jsonb;
begin
  select e.value into s from public.program_versions v, jsonb_array_elements(v.body->'sessions') e
    where v.id = new.version_id and v.client_id = new.client_id and e.value->>'id' = new.session_id;
  if s is null then raise exception 'That session isn''t in this program' using errcode = '22023'; end if;
  if jsonb_typeof(new.sets) <> 'array' or pg_column_size(new.sets) > 100000 then raise exception 'Bad results' using errcode = '22023'; end if;
  for x in select * from jsonb_array_elements(new.sets) loop
    if coalesce(x->>'status','') not in ('done','already_done','skipped','not_reached') then raise exception 'Bad results' using errcode = '22023'; end if;
  end loop;
  new.prescribed := s; new.received_at := now();
  return new;
end $$;
create trigger fill_log before insert on public.session_logs for each row execute function app.fill_log();
revoke all on function app.no_rewrite(), app.fill_log() from public;

-- ---------- functions the coach page calls (access rules above still apply) ----------
create function public.coach_load() returns jsonb language sql stable set search_path = '' as $$
  select jsonb_build_object(
    'coach', (select to_jsonb(c) from public.coaches c where c.user_id = auth.uid()),
    'exercises', coalesce((select jsonb_agg(jsonb_build_object('id',id,'data',data) order by lower(data->>'name')) from public.exercises where not archived),'[]'),
    'templates', coalesce((select jsonb_agg(jsonb_build_object('id',id,'name',name,'items',items) order by lower(name)) from public.templates where not archived),'[]'),
    'clients', coalesce((select jsonb_agg(jsonb_build_object('id',c.id,'name',c.name,'goal',c.goal,'status',c.status,'next_review',c.next_review,'joined',c.user_id is not null,
      'versions', coalesce((select jsonb_agg(to_jsonb(v) order by v.version) from public.program_versions v where v.client_id = c.id),'[]'),
      'logs', coalesce((select jsonb_agg(jsonb_build_object('session_id',l.session_id,'day',l.day,'status',l.status) order by l.day) from public.session_logs l where l.client_id = c.id),'[]'))
      order by lower(c.name)) from public.clients c),'[]')) $$;

create function public.client_load(client uuid) returns jsonb language sql stable set search_path = '' as $$
  select jsonb_build_object(
    'logs', coalesce((select jsonb_agg(to_jsonb(l) order by l.day desc, l.finished_at desc nulls last) from public.session_logs l where l.client_id = client),'[]'),
    'notes', coalesce((select jsonb_agg(to_jsonb(n) order by n.created_at desc) from public.coach_notes n where n.client_id = client),'[]'),
    'phases', coalesce((select jsonb_agg(to_jsonb(p) order by p.position) from public.phases p where p.client_id = client),'[]')) $$;

create function public.save_exercise(item jsonb) returns uuid language plpgsql set search_path = '' as $$
declare r uuid := nullif(item->>'id','')::uuid; d jsonb := item->'data'; a boolean := coalesce((item->>'archived')::boolean,false);
begin
  if coalesce(trim(d->>'name'),'') = '' then raise exception 'Give the exercise a name' using errcode='22023'; end if;
  if r is null then insert into public.exercises(coach_id,data) values (auth.uid(),d) returning id into r;
  else update public.exercises set data = d, archived = a, updated_at = now() where id = r returning id into r;
    if r is null then raise exception 'Not found' using errcode='P0002'; end if; end if;
  return r; end $$;

create function public.save_template(item jsonb) returns uuid language plpgsql set search_path = '' as $$
declare r uuid := nullif(item->>'id','')::uuid;
begin
  if r is null then insert into public.templates(coach_id,name,items) values (auth.uid(), item->>'name', item->'items') returning id into r;
  else update public.templates set name = item->>'name', items = item->'items', archived = coalesce((item->>'archived')::boolean,false), updated_at = now() where id = r returning id into r;
    if r is null then raise exception 'Not found' using errcode='P0002'; end if; end if;
  return r; end $$;

create function public.save_client(item jsonb) returns uuid language plpgsql set search_path = '' as $$
declare r uuid := nullif(item->>'id','')::uuid;
begin
  if r is null then insert into public.clients(coach_id,name,goal,next_review) values (auth.uid(), trim(item->>'name'), coalesce(item->>'goal',''), nullif(item->>'next_review','')::date) returning id into r;
  else update public.clients set name = trim(item->>'name'), goal = coalesce(item->>'goal',''), status = coalesce(item->>'status','active'), next_review = nullif(item->>'next_review','')::date where id = r returning id into r;
    if r is null then raise exception 'Not found' using errcode='P0002'; end if; end if;
  return r; end $$;

-- Publish one or many programs together: all of them land, or none do.
create function public.publish(programs jsonb) returns int language plpgsql set search_path = '' as $$
declare p jsonb; latest int; n int := 0;
begin
  for p in select * from jsonb_array_elements(programs) loop
    if not app.coaches_client((p->>'client_id')::uuid) then raise exception 'Not found' using errcode='P0002'; end if;
    if jsonb_typeof(p->'body'->'sessions') is distinct from 'array' then raise exception 'Bad program' using errcode='22023'; end if;
    perform pg_advisory_xact_lock(hashtext(p->>'client_id'));
    select coalesce(max(version),0) into latest from public.program_versions where client_id = (p->>'client_id')::uuid;
    if latest <> (p->>'base')::int then raise exception 'This program changed since you opened it. Reload and try again.' using errcode='PT409'; end if;
    insert into public.program_versions(client_id,version,effective_on,body,change_note)
      values ((p->>'client_id')::uuid, latest+1, (p->>'effective_on')::date, p->'body', coalesce(p->>'change_note',''));
    n := n+1;
  end loop; return n; end $$;

create function public.save_phases(client uuid, items jsonb) returns void language plpgsql set search_path = '' as $$
begin
  if not app.coaches_client(client) then raise exception 'Not found' using errcode='P0002'; end if;
  delete from public.phases where client_id = client;
  insert into public.phases(client_id,position,name,criteria,starts_on,ends_on,state)
    select client, (o-1)::int, x->>'name', coalesce(x->>'criteria',''), nullif(x->>'starts_on','')::date, nullif(x->>'ends_on','')::date, coalesce(x->>'state','next')
    from jsonb_array_elements(items) with ordinality t(x,o); end $$;

create function public.add_note(client uuid, note text) returns void language sql set search_path = '' as
$$ insert into public.coach_notes(client_id,body) values (client, trim(note)) $$;

-- One-time code, valid seven days. Only its fingerprint is stored. A new code replaces the old one.
create function public.create_invite(client uuid) returns text language plpgsql security definer set search_path = '' as $$
declare a text := 'ABCDEFGHJKMNPQRSTVWXYZ23456789'; b bytea := extensions.gen_random_bytes(12); c text := ''; i int;
begin
  if not app.coaches_client(client) then raise exception 'Not found' using errcode='P0002'; end if;
  for i in 0..11 loop c := c || substr(a, 1 + get_byte(b,i) % length(a), 1); end loop;
  insert into public.invites values (client, encode(extensions.digest(c,'sha256'),'hex'), now() + interval '7 days')
    on conflict (client_id) do update set code_hash = excluded.code_hash, expires_at = excluded.expires_at;
  return substr(c,1,4)||'-'||substr(c,5,4)||'-'||substr(c,9,4); end $$;

-- ---------- functions the patient's app calls ----------
create function public.claim_invite(code text) returns jsonb language plpgsql security definer set search_path = '' as $$
declare k uuid; h text := encode(extensions.digest(regexp_replace(upper(code),'[^A-Z0-9]','','g'),'sha256'),'hex');
begin
  if auth.uid() is null then raise exception 'Sign in first' using errcode='42501'; end if;
  if app.is_coach() then raise exception 'Coaches can''t use a patient invite' using errcode='42501'; end if;
  delete from public.invites where code_hash = h and expires_at > now() returning client_id into k;
  if k is null then raise exception 'That code didn''t work. It may have been used or expired.' using errcode='22023'; end if;
  update public.clients set user_id = null where user_id = auth.uid() and id <> k;
  update public.clients set user_id = auth.uid() where id = k;
  return jsonb_build_object('client_id', k); end $$;

create function public.my_program() returns jsonb language sql stable security definer set search_path = '' as $$
  select jsonb_build_object('client_id', c.id, 'name', c.name, 'coach', h.name, 'status', c.status,
    'versions', coalesce((select jsonb_agg(jsonb_build_object('id',v.id,'version',v.version,'effective_on',v.effective_on,'body',v.body) order by v.version) from public.program_versions v where v.client_id = c.id),'[]'),
    'logs', coalesce((select jsonb_agg(jsonb_build_object('id',l.id,'session_id',l.session_id,'day',l.day,'status',l.status) order by l.day) from public.session_logs l where l.client_id = c.id),'[]'))
  from public.clients c join public.coaches h on h.user_id = c.coach_id where c.user_id = auth.uid() and c.status <> 'ended' $$;

create function public.submit_log(log jsonb) returns void language sql set search_path = '' as $$
  insert into public.session_logs(id,client_id,version_id,session_id,day,status,started_at,finished_at,sets)
  values ((log->>'id')::uuid,(log->>'client_id')::uuid,(log->>'version_id')::uuid,log->>'session_id',(log->>'day')::date,log->>'status',(log->>'started_at')::timestamptz,(log->>'finished_at')::timestamptz,coalesce(log->'sets','[]'))
  on conflict (id) do nothing $$;

revoke all on function public.coach_load(), public.client_load(uuid), public.save_exercise(jsonb), public.save_template(jsonb), public.save_client(jsonb), public.publish(jsonb), public.save_phases(uuid,jsonb), public.add_note(uuid,text), public.create_invite(uuid), public.claim_invite(text), public.my_program(), public.submit_log(jsonb) from public, anon;
grant execute on function public.coach_load(), public.client_load(uuid), public.save_exercise(jsonb), public.save_template(jsonb), public.save_client(jsonb), public.publish(jsonb), public.save_phases(uuid,jsonb), public.add_note(uuid,text), public.create_invite(uuid), public.claim_invite(text), public.my_program(), public.submit_log(jsonb) to authenticated;
