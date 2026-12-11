-- Sustained: database setup. Paste this whole file into the Supabase SQL editor and run it once.
-- Row-level security means each signed-in user can read and write only their own rows.

-- One row per user: the app's saved progress.
create table if not exists public.progress (
  user_id uuid primary key default auth.uid() references auth.users (id) on delete cascade,
  state jsonb not null,
  updated_at timestamptz not null default now()
);
alter table public.progress enable row level security;
drop policy if exists "own progress" on public.progress;
create policy "own progress" on public.progress
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- Daily Climb: one result per user per day.
create table if not exists public.climb_results (
  day date not null,
  user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  steps smallint not null check (steps between 0 and 10),
  created_at timestamptz not null default now(),
  primary key (day, user_id)
);
alter table public.climb_results enable row level security;
drop policy if exists "post own result" on public.climb_results;
create policy "post own result" on public.climb_results
  for insert with check (auth.uid() = user_id and day between current_date - 2 and current_date + 2);
drop policy if exists "read own results" on public.climb_results;
create policy "read own results" on public.climb_results
  for select using (auth.uid() = user_id);

-- Everyone's results for one day, as eleven counts (steps 0 to 10). No user ids leave the database.
create or replace function public.climb_counts(d date)
returns int[] language sql stable security definer set search_path = public as $$
  select array(
    select (select count(*) from public.climb_results r where r.day = d and r.steps = s)::int
    from generate_series(0, 10) as s order by s
  );
$$;
revoke all on function public.climb_counts(date) from public, anon;
grant execute on function public.climb_counts(date) to authenticated;

-- Climb length. The Daily Climb had ten questions until December 2026 and has five since. Older app versions post
-- without n, so their rows default to 10 and stay out of the five-question curve.
alter table public.climb_results add column if not exists n smallint not null default 10 check (n between 1 and 10);

-- Every Daily Climb of a given length ever posted, all days together, as counts for steps 0 to qs. Only counts leave the
-- database: no user ids, no dates. Signed-out players can read it too, so everyone sees the same curve.
drop function if exists public.climb_counts_all();
create or replace function public.climb_counts_all(qs int default 5)
returns int[] language sql stable security definer set search_path = public as $$
  select array(
    select count(r.steps)::int
    from generate_series(0, qs) as s left join public.climb_results r on r.steps = s and r.n = qs
    group by s order by s
  );
$$;
revoke all on function public.climb_counts_all(int) from public;
grant execute on function public.climb_counts_all(int) to anon, authenticated;

-- Account deletion from inside the app (App Store guideline 5.1.1(v)). Deleting the user removes their rows too.
create or replace function public.delete_my_account()
returns void language plpgsql security definer set search_path = public as $$
begin
  delete from auth.users where id = auth.uid();
end;
$$;
revoke all on function public.delete_my_account() from public, anon;
grant execute on function public.delete_my_account() to authenticated;

-- Sign in with Apple refresh tokens, kept only so a deleted account can be revoked with Apple (technote TN3194).
-- Row-level security is on with no policies, so only the server-side functions in supabase/functions can use it.
create table if not exists public.apple_tokens (
  user_id uuid primary key references auth.users (id) on delete cascade,
  refresh_token text not null,
  created_at timestamptz not null default now()
);
alter table public.apple_tokens enable row level security;
