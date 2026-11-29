# Launch checklist: the first public release of OpenReplicant

Drafted 2026-11-28 from shallow clones of Substrate, Morphogen, the kernel and openreplicant.github.io (read-only; nothing in them was changed). It lists what a stranger meets today, what is broken or missing, and what only the owner can decide. Memory held on the owner's own computer was not available, so anything that depends on it is marked "owner".

## The launch, as the repos define it

The offer the site already makes (home and `/services/`): **Morphogen mapping small and medium businesses, finding where they lose money and time, and writing each finding up as an implementation project with a target and a measure** (Substrate S-210, S-217). Proof today: the Fernhill demo (made-up kitchen firm), whose scripted run went from material to report with all 8 checks passing. The stack (Substrate, kernel) is the optional second layer, not what the first customer buys.

So the launch has three parts: the **offer** (site and sample report), the **kit** a customer or consultant can run (Morphogen), and the **stack** for people who want to try it (Substrate preview, kernel 0.1.0).

## Status by repository

| Repository | Version and state | Evidence read |
| --- | --- | --- |
| Morphogen | kit works on files only; Claude Code plugin 0.9.0; Fernhill demo with report, map, a judged cell (held-out cost error 12.4% to 3.4%, pass, 7 runs, p = 0.008) | fresh clone, `pip install -e .`, tests: 312 passed, 44 skipped, 1 failed (below) |
| Kernel | v0.1.0 tagged 2026-11-27, images `ghcr.io/openreplicant/kernel*:0.1.0`, `docs/offer.md` lists engagements | docs only; stack not started here |
| Substrate | `0.1.0-preview.1`; its own README says "not something to build on yet"; re-cut unfinished (default distribution is next) | docs only; its claimed checks (bootstrap, up, check, tests) not rerun here |
| Site | Astro; `/services/` is current and matches S-210; deploy workflow present | pages read |

## Blockers: a stranger would hit these

1. **No working contact address.** Five places use `…@openreplicant.example` (`services.astro` marks it "PLACEHOLDER: set the real one before launch"; also onepage, contribute, saas). Nobody can reach you. Owner: pick the address and the domain it lives on.
2. **No price, no way to buy.** `/services/` says "Talk to us" and states no price, length or what the first call covers. See `docs/business-plan-draft.md` for a proposed shape.
3. **Stale pages contradict the offer.** `/product/` describes Morphogen as "self-managing AI infrastructure" (MAPE-K, self-modifying "G2/G3"), and `/saas/` promises hosted Morphogen with a waitlist; Morphogen's own README now says it is a kit with a judge at its core. Both are in the top nav next to `/services/`. Either rewrite or remove them from the nav before launch.
4. **Site README says "Testing...".** Cosmetic, one line.
5. **The sample report is made up.** The page says so, which is right, but a buyer asks "have you done this for a real firm?" Plan step 4 (prospecting on three real firms) is not done, and S-188 says the first customers are "the most valuable even if they don't pay a dime". The launch needs at least one real engagement or a real prospect list to point to.
6. **Licence and public status are marked as the owner's to decide** in `substrate/docs/plan.md` ("The owner's to decide"). The repos already carry Apache-2.0 and are public; confirm that is the decision, and that the name "OpenReplicant" and the domain are settled.

## Defects and rough edges found

- **The kernel's `0.1.0` images are not on ghcr.** `ghcr.io/openreplicant/kernel` and `kernel-postgres` list only `main` and commit-hash tags; `docker pull ...:0.1.0` returns "not found", though the kernel README, its release notes and Substrate's pins name `0.1.0`. Checked 2026-11-29 against the registry's tag list. A stranger who follows the README with the images, not a build, stops here. (Details: `trials/experiment-registry/README.md`.)
- **`kk up` fails to build behind a proxy** (pip inside the build cannot reach PyPI). Not a launch blocker for most users; it was hit in a cloud sandbox.
- **Morphogen test `tests/test_status.py::FreshStart::test_command_line` fails on a fresh clone** (`uv run morphogen status`: "Failed to spawn: morphogen"). Seen in this container only; it may be this environment, not the repo. Rerun on a clean machine; if it fails there, a first user's `morphogen status` fails.
- **`demos/fernhill/run.sh` needs** git, python3, uv, Podman, and a signed-in Claude Code, and spends a Claude Code session. That is fine for a consultant; say so in the README, since a customer reading it will not have all four.
- **Substrate's checks were not rerun.** Its release notes record a clean pass on 2026-11-27 on Ubuntu 24.04 with rootless Podman. Run `scripts/bootstrap.sh`, `up.sh`, `check.sh` and `test.sh` once on a second machine before telling anyone to install it.
- **The kernel's offer (`docs/offer.md`) and Morphogen's mapping offer are two offers.** The page says they are separate. The launch should lead with one (the mapping offer) and treat the kernel pilots as a follow-on.
- **Fund and Basilisk Indulgence pages** (`/fund`, `/contribute`) are research-funding pages with placeholder accounts (`#TBD-github-sponsors`, `#TBD-open-collective`; `funding.yaml` all zeros). Fine to keep; do not link them from the launch announcement until the accounts exist.

## Ordered work

| # | What | Done when | Who |
| --- | --- | --- | --- |
| 1 | Settle name, domain, contact address, licence, public status | one address receives mail; `.example` gone from the site | owner |
| 2 | Fix the nav: rewrite or drop `/product/` and `/saas/`; fix the README | no page contradicts `/services/` | session |
| 3 | Put a price and a pilot shape on `/services/` | a visitor knows what a first call and a first engagement cost and take | owner decides; session drafts |
| 4 | Run the Morphogen test suite and the Fernhill run on a clean machine | suite green; run reaches 8/8 | owner's machine or CI |
| 5 | Prospecting on three real firms (plan step 4) | three opportunity lists the owner would open a conversation with | session, owner judges |
| 6 | One real engagement, free if need be (S-188), written up with the firm's consent | a report on real material, publishable or quotable | owner |
| 7 | Rerun Substrate's checks on a second machine | `bootstrap`, `up`, `check`, `test` all pass | owner's machine |
| 8 | Announce: site, sample report, Morphogen repo, one post | links work from a logged-out browser | owner |

Steps 1, 3 and 6 are the owner's. 2, 4 and 5 can start now.

## What this checklist does not know

- Anything held in the owner's local Claude Code memory (prospects, conversations, pricing thoughts, earlier decisions). Add it and this list changes.
- Whether any of the five `.example` addresses already forwards somewhere.
- Whether the sibling repositories have open issues or branches the clones (depth 1, default branch only) did not show.
