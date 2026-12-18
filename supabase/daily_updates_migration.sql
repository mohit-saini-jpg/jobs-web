-- Migration: homepage manual sections, editable from /vle/admin/ (no rebuild).
-- Run this ONCE in the Supabase SQL Editor (after site_settings_migration.sql,
-- since it reuses admin_users).
--
-- Sections: "Govt Scheme & Yojna", "ImportantCSC PDF", "ImportantCSC link",
-- "Today Updates" (exact section titles from dailyupdates.json).
--
-- How it works:
--   * dailyupdates.json stays the build/SEO source (no-JS, detail pages).
--   * A row in daily_updates is an OVERRIDE on top of that file:
--       is_active = true  -> new item, shown at the top of its homepage card
--                            right away (daily-updates-live.js).
--       is_active = false -> hide that item (matched by section + url) from
--                            the homepage card and section listing.
--   * Next "Auto Update Jobs" run: scripts/sync_daily_updates.py merges the
--     rows into dailyupdates.json (new items get a /jobs/<slug>/ page; hidden
--     items get "hidden": true, their page URL stays alive).
--
-- Who can do what (RLS):
--   * anyone (anon)       -> read (the homepage needs it without login)
--   * admin_users members -> insert / update / delete
--
-- Make yourself admin (once): Supabase Dashboard -> Authentication -> Users,
-- copy your user's UUID, then run:
--   insert into public.admin_users (id) values ('<your-auth-user-uuid>')
--   on conflict do nothing;

create table if not exists public.daily_updates (
  id         bigint generated always as identity primary key,
  section    text not null check (section in (
               'Govt Scheme & Yojna', 'ImportantCSC PDF',
               'ImportantCSC link', 'Today Updates')),
  name       text not null check (char_length(name) between 3 and 200),
  url        text not null check (url ~* '^https?://' and char_length(url) <= 1000),
  is_active  boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists daily_updates_section_idx
  on public.daily_updates (section, created_at desc);

alter table public.daily_updates enable row level security;

drop policy if exists "daily_updates: public read" on public.daily_updates;
create policy "daily_updates: public read" on public.daily_updates
  for select to anon, authenticated
  using (true);

drop policy if exists "daily_updates: admin insert" on public.daily_updates;
create policy "daily_updates: admin insert" on public.daily_updates
  for insert to authenticated
  with check (exists (select 1 from public.admin_users a where a.id = auth.uid()));

drop policy if exists "daily_updates: admin update" on public.daily_updates;
create policy "daily_updates: admin update" on public.daily_updates
  for update to authenticated
  using (exists (select 1 from public.admin_users a where a.id = auth.uid()))
  with check (exists (select 1 from public.admin_users a where a.id = auth.uid()));

drop policy if exists "daily_updates: admin delete" on public.daily_updates;
create policy "daily_updates: admin delete" on public.daily_updates
  for delete to authenticated
  using (exists (select 1 from public.admin_users a where a.id = auth.uid()));
