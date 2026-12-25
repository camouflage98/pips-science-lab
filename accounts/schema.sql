-- Family accounts for Pip's science lab. Runs on Supabase (Postgres). Paste it into the SQL editor once.
--
-- The tables sit in the schema "private", which the web service does not serve, and no visitor role may read them.
-- The page can only call the functions in "public" at the end. Each one takes the family from the login itself,
-- never from what the page sends, so one family cannot ask for another family's data.

create schema if not exists private;
revoke all on schema private from public;

-- the login service keeps the email address, in auth.users. Nothing here repeats it
create table private.families(
  id uuid primary key references auth.users(id) on delete cascade,
  agreed_version text not null,                       -- which wording of the permission the parent agreed to
  agreed_at timestamptz not null default now(),
  active_on date not null default current_date);

create table private.children(
  id uuid primary key,
  family uuid not null references private.families(id) on delete cascade,
  name text not null check (name = btrim(name) and char_length(name) between 1 and 12 and name !~ '[@[:cntrl:]]'),
  hue smallint not null check (hue between 0 and 5),
  progress jsonb not null default '{}',               -- {"gravity":[1,1,0]}
  tries jsonb not null default '{}',                  -- {"gravity":2}
  last text,
  day date,
  added_on date not null default current_date);
create unique index on private.children(family, lower(name));

-- who may see the totals. Add yourself by hand, see README.md
create table private.owners(id uuid primary key references auth.users(id) on delete cascade);

-- a second lock: even if someone grants access to these tables by mistake, no row is visible
alter table private.families enable row level security;
alter table private.children enable row level security;
alter table private.owners enable row level security;

-- the signed-in person
create function private.me() returns uuid language plpgsql stable set search_path = '' as $$
declare u uuid := auth.uid();
begin
  if u is null or not exists(select 1 from auth.users where id = u) then raise exception 'Please sign in again.'; end if;
  return u;
end $$;

-- the signed-in family, which exists only after a parent agreed
create function private.my_family() returns uuid language plpgsql set search_path = '' as $$
declare u uuid := private.me();
begin
  update private.families set active_on = current_date where id = u and active_on <> current_date;
  if not exists(select 1 from private.families where id = u) then raise exception 'A parent has to agree first.'; end if;
  return u;
end $$;

-- was an email code typed in the last few minutes? A login that is only kept alive does not count
create function private.need_fresh_code(minutes int) returns void language plpgsql stable set search_path = '' as $$
declare t bigint;
begin
  select max((a->>'timestamp')::bigint) into t
    from jsonb_array_elements(case when jsonb_typeof(auth.jwt()->'amr') = 'array' then auth.jwt()->'amr' else '[]' end) a
    where jsonb_typeof(a) = 'object' and a->>'method' = 'otp';
  if t is null or t < extract(epoch from now()) - minutes * 60 then raise exception 'Please type a new email code first.'; end if;
end $$;

create function private.state(c private.children) returns jsonb language sql stable set search_path = '' as $$
  select c.progress || jsonb_strip_nulls(jsonb_build_object('tries', c.tries, 'last', c.last, 'day', c.day)) $$;

-- Pages call these ------------------------------------------------------------------------------------------------

create function public.my_account() returns jsonb language plpgsql security definer set search_path = '' as $$
declare u uuid := private.me();
begin
  update private.families set active_on = current_date where id = u and active_on <> current_date;
  return jsonb_build_object(
    'email', (select email from auth.users where id = u),
    'agreed', exists(select 1 from private.families where id = u),
    'owner', exists(select 1 from private.owners where id = u),
    'children', coalesce((select jsonb_agg(jsonb_build_object('id', c.id, 'name', c.name, 'hue', c.hue, 'state', private.state(c)) order by c.added_on, c.name)
      from private.children c where c.family = u), '[]'));
end $$;

create function public.agree(p_version text) returns void language plpgsql security definer set search_path = '' as $$
declare u uuid := private.me();
begin
  if p_version is null or p_version !~ '^[a-z0-9.-]{1,20}$' then raise exception 'Unknown permission text.'; end if;
  insert into private.families(id, agreed_version) values (u, p_version)
    on conflict (id) do update set agreed_version = excluded.agreed_version, agreed_at = now();
end $$;

-- the page picks the id, so sending the same child twice after a lost connection adds it once
create function public.add_child(p_child uuid, p_name text, p_hue int) returns void language plpgsql security definer set search_path = '' as $$
declare f uuid := private.my_family();
begin
  perform 1 from private.families where id = f for update;
  if exists(select 1 from private.children where id = p_child and family = f) then return; end if;
  if (select count(*) from private.children where family = f) >= 6 then raise exception 'An account can hold six children.'; end if;
  insert into private.children(id, family, name, hue) values (p_child, f, btrim(p_name), p_hue);
exception
  when unique_violation then raise exception 'Someone already has that name. Try another one.';
  when check_violation or not_null_violation or string_data_right_truncation or numeric_value_out_of_range then raise exception 'Use a nickname of 1 to 12 letters.';
end $$;

create function public.edit_child(p_child uuid, p_name text, p_hue int) returns void language plpgsql security definer set search_path = '' as $$
declare f uuid := private.my_family();
begin
  update private.children set name = btrim(p_name), hue = p_hue where id = p_child and family = f;
  if not found then raise exception 'That child is not in this account.'; end if;
exception
  when unique_violation then raise exception 'Someone already has that name. Try another one.';
  when check_violation or not_null_violation or string_data_right_truncation or numeric_value_out_of_range then raise exception 'Use a nickname of 1 to 12 letters.';
end $$;

create function public.clear_child(p_child uuid) returns void language plpgsql security definer set search_path = '' as $$
declare f uuid := private.my_family();
begin
  update private.children set progress = '{}', tries = '{}', last = null, day = null where id = p_child and family = f;
  if not found then raise exception 'That child is not in this account.'; end if;
end $$;

create function public.remove_child(p_child uuid) returns void language plpgsql security definer set search_path = '' as $$
begin
  delete from private.children where family = private.my_family() and id = p_child;
end $$;

-- adds finished steps to what is stored. It never takes one away, so two devices cannot undo each other
create function public.save_progress(p_child uuid, p_steps jsonb default '{}', p_tries jsonb default '{}', p_last text default null, p_day date default null)
returns void language plpgsql security definer set search_path = '' as $$
declare f uuid := private.my_family(); c private.children; k text; v jsonb; old jsonb;
begin
  select * into c from private.children where id = p_child and family = f for update;
  if not found then raise exception 'That child is not in this account.'; end if;
  if jsonb_typeof(p_steps) is distinct from 'object' or jsonb_typeof(p_tries) is distinct from 'object'
     or p_last !~ '^[a-z]{2,12}$' or pg_column_size(p_steps) + pg_column_size(p_tries) > 12000 then raise exception 'Unknown progress.'; end if;
  for k, v in select * from jsonb_each(p_steps) loop
    if k !~ '^[a-z]{2,12}$' or k in ('tries', 'last', 'day') or v::text !~ '^\[[01], [01], [01]\]$' then raise exception 'Unknown progress.'; end if;
    old := coalesce(c.progress->k, '[0, 0, 0]');
    c.progress := c.progress || jsonb_build_object(k, jsonb_build_array(
      greatest((old->>0)::int, (v->>0)::int), greatest((old->>1)::int, (v->>1)::int), greatest((old->>2)::int, (v->>2)::int)));
  end loop;
  for k, v in select * from jsonb_each(p_tries) loop
    if k !~ '^[a-z]{2,12}$' or v::text !~ '^[1-9][0-9]?$' then raise exception 'Unknown progress.'; end if;
    c.tries := c.tries || jsonb_build_object(k, v);
  end loop;
  if (select count(*) from jsonb_object_keys(c.progress)) > 200 or (select count(*) from jsonb_object_keys(c.tries)) > 200 then raise exception 'Unknown progress.'; end if;
  if p_day > current_date + 1 or p_day < date '2020-01-01' then p_day := null; end if;
  update private.children set progress = c.progress, tries = c.tries, last = coalesce(p_last, c.last), day = greatest(c.day, p_day) where id = c.id;
end $$;

-- everything that is stored about the family, for the parent to keep
create function public.my_data() returns jsonb language plpgsql security definer set search_path = '' as $$
declare f uuid := private.my_family();
begin
  perform private.need_fresh_code(10);
  return (select jsonb_build_object('email', u.email, 'signed_up', u.created_at, 'agreed_to', x.agreed_version, 'agreed_at', x.agreed_at, 'last_active', x.active_on,
    'children', coalesce((select jsonb_agg(jsonb_build_object('nickname', c.name, 'pip_color', c.hue, 'added', c.added_on, 'last_played', c.day, 'last_chapter', c.last, 'steps', c.progress, 'quiz_tries', c.tries) order by c.added_on, c.name)
      from private.children c where c.family = f), '[]'))
    from private.families x join auth.users u on u.id = x.id where x.id = f);
end $$;

-- erases the login too, and with it every child. A parent who does not agree uses this as well, with the code they just typed
create function public.delete_account() returns void language plpgsql security definer set search_path = '' as $$
declare u uuid := private.me();
begin
  perform private.need_fresh_code(10);
  delete from auth.users where id = u;
end $$;

-- numbers for the owner: totals only, never a name, an email or a single family
create function public.owner_totals() returns jsonb language plpgsql security definer set search_path = '' as $$
declare u uuid := private.me();
begin
  if not exists(select 1 from private.owners where id = u) then raise exception 'This page is for the owner.'; end if;
  perform private.need_fresh_code(720);
  return (with s as (
      select e.key as id, (e.value->>0)::int a, (e.value->>1)::int b, (e.value->>2)::int q, (c.tries->>e.key)::int t
      from private.children c, jsonb_each(c.progress) e)
    select jsonb_build_object(
      'families', (select count(*) from private.families),
      'new_families', (select count(*) from private.families where agreed_at > now() - interval '30 days'),
      'children', (select count(*) from private.children),
      'active', (select count(*) from private.children where day > current_date - 7),
      'finished', (select count(*) from s where a + b + q = 3),
      'chapters', coalesce((select jsonb_object_agg(id, n) from (select id, jsonb_build_object('started', count(*), 'one', sum(a), 'two', sum(b), 'finished', count(*) filter (where a + b + q = 3), 'tries', round(avg(t), 1)) n from s group by id) g), '{}')));
end $$;

-- housekeeping: forget emails that never agreed after a day, and families that have not visited for a year.
-- README.md shows how to run it every night
create function private.clean_up() returns void language sql set search_path = '' as $$
  delete from auth.users u where not exists(select 1 from private.owners o where o.id = u.id) and (
    (u.created_at < now() - interval '1 day' and not exists(select 1 from private.families f where f.id = u.id))
    or exists(select 1 from private.families f where f.id = u.id and f.active_on < current_date - 365)) $$;

-- only signed-in people may call the page functions, and nobody may call the private ones
revoke execute on all functions in schema private from public;
do $$ declare fn text; begin
  foreach fn in array array['my_account()', 'agree(text)', 'add_child(uuid,text,int)', 'edit_child(uuid,text,int)', 'clear_child(uuid)', 'remove_child(uuid)',
    'save_progress(uuid,jsonb,jsonb,text,date)', 'my_data()', 'delete_account()', 'owner_totals()'] loop
    execute format('revoke execute on function public.%s from public, anon', fn);
    execute format('grant execute on function public.%s to authenticated', fn);
  end loop;
end $$;
