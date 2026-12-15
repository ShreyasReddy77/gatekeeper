-- The final run's results, one row per review setup (ticket #6). gatekeeper.final runs this file before every
-- upsert, so each statement may run again safely. The columns are gatekeeper.final.SetupResult's fields.
create table if not exists setup_results (
  setup text primary key,
  tasks integer not null,
  k integer not null,
  conversations integer not null,  -- Conversations measured (tasks x k): the run count the spec asks for.
  pass_1 double precision not null,
  pass_1_low double precision not null,
  pass_1_high double precision not null,
  pass_k double precision not null,
  pass_k_low double precision not null,
  pass_k_high double precision not null,
  tool_accuracy double precision not null,
  human_load double precision not null,
  mistakes_stopped integer not null,
  mistakes_let_through integer not null,
  correct_actions_denied integer not null,
  escalation_rate double precision not null,
  tokens_per_conversation double precision not null,
  cost_usd_per_conversation double precision not null,
  seconds_per_conversation double precision not null
);

-- The website reads with the public (anon) key. This project grants new tables to no API role, so anon gets SELECT
-- only. RLS on with one select policy as well: should a wider grant ever appear, anon still may change nothing.
-- This script connects as the table owner, which RLS does not bind.
grant select on setup_results to anon;
alter table setup_results enable row level security;
drop policy if exists "anyone may read results" on setup_results;
create policy "anyone may read results" on setup_results for select to anon using (true);
