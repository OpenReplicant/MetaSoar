-- Module install: the experiment verifier. Run once as a superuser (modules/_template/migration.sql shows the pattern).
-- The verifier must know whether a registration was approved by a person and when it was applied, but a plain agent sees only
-- its own change sets (row-level security on kernel.change_set). This view says only that: which lane, whether a person
-- decided it, and when. It exposes no ops and no notes.
set role kk_owner;
create or replace view api.change_set_decisions as
select id, lane, status, (decided_by is not null) as decided, decided_at, applied_at from kernel.change_set;
grant select on api.change_set_decisions to kk_agent;
reset role;
