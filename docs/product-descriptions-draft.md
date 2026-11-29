# Product descriptions: draft 1

Drafted 2026-11-29 from the four repositories' READMEs and what has been run in this session. Each card says what it is, who it is for, what you can do with it today, and its honest status. Status words: **Ready** (installs and passes its own tests on a fresh clone), **Preview** (works, will change), **Research** (a result, not a product). Edit freely; nothing here has been published.

## 1. Morphogen: a judge for changes, and a kit for mapping a system

**One line:** Map a system, catalogue the options for each part, and let any optimiser or coding agent improve it behind a judge that cannot be gamed.

**For:** people who tune prompts, settings, functions or workflows with an agent and want to know the improvement is real; consultants who map a business.

**What you get:** a Claude Code plugin and a Python package; a map of a system as plain files (Backstage catalog format, no database); a catalogue of options per part; a judge that holds its rules fixed, measures outside the code, tests on cases the optimiser never saw, and writes a log nobody can quietly edit.

**Try it:** clone, `pip install -e .`, run the Fernhill demo (a made-up kitchen firm: the quote calculator's cost error fell from 12.4% to 3.4% on jobs it never saw, judged pass over 7 runs).

**Status:** Ready for the kit and the judge (312 of 313 tests passed on a fresh clone, one environment-specific failure to recheck). The unattended end-to-end demo needs Claude Code signed in, Podman and uv.

## 2. Knowledge Kernel: memory with receipts

**One line:** Postgres made into a store where every fact cites its source, shows how sure it is, and is approved by a person before it counts.

**For:** developers who want agents to remember across sessions with provenance; organisations that want documented-versus-actual process maps from their logs and interviews.

**What you get:** claims with sources and quotes, belief scores, scoped access enforced by the database, a review lane, an MCP server for any agent harness, a browser desktop, and modules for process logs, BPMN, chats and agent sessions.

**Try it:** the twenty-minute process demo (`kk demo`), or connect a project to your agent in one command (`kk up`).

**Status:** Preview. Source builds and runs (loaded and verified here). The published images are **not** at the `0.1.0` tag the README names (only `main` and commit tags exist), so use the source build or `main` until that is fixed.

## 3. Substrate: the configured stack

**One line:** An agent harness (Claude Code first) with the kernel and Morphogen installed, a model gateway and local models, so a person can work with an assistant that remembers and gates what it does.

**For:** people who want to try the whole stack; builders who want a default distribution.

**Status:** Preview (`0.1.0-preview.1`). Its own README says names, services and settings will change and it is not yet something to build on. Lead with 1 and 2; show this as "where it is going".

## 4. MetaSoar: open research on agents that get better from experience

**One line:** Experiments, registered before they run and published whether they work, on small models that need hand-holding to manage real work.

**For:** researchers and builders of agents on small or local models.

**What you get:** an OpenEnv environment of a project manager's day (43 scenarios, ten simulated days, a scripted owner); a runner for any OpenAI-compatible endpoint; scorer and prompts for each round; an experiment register with a falsifier per experiment; a prototype registry on the kernel that refuses verdicts that skip the order (registered, approved, then run, same commit, same items).

**Results so far (all in the repository):** Haiku and Sonnet route 38 of 43 scenarios, Inkling 30 and LFM3 9; environment changes lifted Inkling to 35 to 40 and train-day routing from 0.68 to 0.81 (in-sample); a rule-derived facts block hurt; a slow model's notes lifted LFM3 by about 10 points over four days but its interval touches zero.

**Status:** Research. The held-out days have not been run.

## 5. The consulting offer: "where the margin goes"

**One line:** We map your business and its systems from your own documents, data and people, find where money and time leak, and write each finding up as a project with a target and a measure; where it can be tested, Morphogen judges it on cases it never saw.

**For:** owner-operated and 10 to 200 person firms with an export of their jobs, orders or tickets.

**What you get:** a map where every claim cites its source; an opportunity report with numbers a script recomputes; implementation projects with targets; judged results. You keep the files; it is Apache-2.0.

**Sample:** the Fernhill report (made up, real method): quoted 35% on cost, realised 16%, about £53,000 a year in one calculator.

**Needed before it can be sold:** a contact address, a price and pilot shape, one real engagement (free is fine), see `docs/launch-checklist.md` and `docs/business-plan-draft.md`.

## 6. The research lab: fund a test, volunteer compute

**One line:** Pick an open question, see its falsifier and cost, and pay for that test. You get the result either way; refutations are published.

**Exists:** the site's `/fund/` page and eight research directions with hours and falsifiers; payment links and accounts are placeholders. **Missing:** a legal home for the money (fiscal host, non-profit or your business entity), the accounts, and the volunteer-compute path below.

### Volunteer compute: what holds up and what does not

| Option | Verdict |
| --- | --- |
| **A person runs a job on their own machine** (public data, open code, our container) | Feasible. The risk is trust: a volunteer can return wrong numbers. Mitigate by running the same job on two machines and comparing, keeping the held-out cases off volunteer machines, and having the verifier recompute from the per-item results, as in the registry prototype. |
| **A person runs a job with their own free tier** (their Kaggle hours, their Oracle free VM) | Feasible if they run it themselves under their own login. We never hold their credentials. Each platform's terms about automated or shared use need reading first; I have not checked Kaggle's or Oracle's. |
| **Sharing a Claude, Gemini or Grok subscription** | Do not build on this. Consumer subscriptions are personal, typically forbid sharing access and automated use beyond the product's intent, and handing over a login is a security risk to the volunteer. I looked at Anthropic's consumer and commercial terms earlier in this session (they restrict using the service to build competing models); I have not read the others'. A volunteer using their own subscription to run their own job on their own screen is a different thing from us driving it. |
| **Metered credits per user** (their API key, their budget) | Workable as "bring your own key to run this test yourself", with the key never leaving their machine and a spend cap. Not as a pool we draw from. |

### Money
- **Pledged money for a specific test is a promise.** Say what happens if the test does not run (refund, or roll to another direction), and state that results are published either way and no outcome is guaranteed.
- **Do not take payments before there is a legal home for them.** A fiscal host holds the funds for a project; a non-profit or your business entity can hold them directly. The earlier note on Open Collective and GitHub Sponsors applies.
- **Keep two ledgers:** the public research fund, and your paid consulting.
