# OpenReplicant business plan: draft 1

Drafted 2026-11-28 from the four repositories' own documents and the market research already in `substrate/docs/research/…/market_revenue.md` (2026-11-23; vendor and agency blogs, asking prices, not transacted ones). It has no data from the owner's own memory, no customer conversations and no cost figures beyond what the repos hold. Every figure below says where it comes from; "proposal" marks mine, for the owner to change.

## 1. What is sold

**A mapping and optimisation engagement for small and medium businesses**, as `/services/` already describes: the firm mapped as files from its own documents, data and people; an opportunity report with numbers a script recomputes; each opportunity written as an implementation project with a target and a measure; and, where a change can be tested, a Morphogen verdict on cases the optimiser never saw (S-210, S-217).

The sample: Fernhill Kitchens (made up, 11 people). The report finds a quote calculator under-costing all 50 completed jobs (intended margin 35%, realised 16.3%): about £53,000 a year, and a quote-speed effect on win rate (80% within 5 days, 0 of 16 at 15 days or more). A judged cell cut the calculator's held-out cost error from 12.4% to 3.4%. The firm's own limits: "software a few hundred a month if it earns it", payback inside a year, no new hire.

**What is not sold at first:** the Substrate stack, the kernel's process-mining pilots and self-healing MAPE-K operations (`kernel/docs/offer.md`), and hosted SaaS. They stay available as follow-ons and as the open-source story.

## 2. Who buys

- **Buyer:** the owner-operated or 10 to 200 person firm that already uses AI tools and cannot connect them to its own data and processes. Evidence: Thryv (April 2026, 561 US SMB decision-makers) 66% use AI, 70% want more training; Goldman Sachs 10,000 Small Businesses (early 2026) about 76% use AI and only 14% have integrated it into core operations (the page returned 403 when the research read it; verify before quoting).
- **Channel:** IT firms that serve SMBs. Kaseya's 2026 MSP survey (vendor-affiliated): 48% rank AI and automation the top client need, 13% earn meaningful revenue from it. They have the clients and lack the delivery capacity.
- **Sell the outcome** (margin found, time saved), not "ontology" or "AI infrastructure". The research found no buyer purchasing ontology as such.
- **Best-fit first customers:** firms like Fernhill: job- or order-based, with an export (job sheet, orders, tickets) and a number that leaks money. Trades, small manufacturers, agencies, distributors.

## 3. Offer and price (proposal)

Market asking prices (vendor and agency blogs, directional): AI readiness audits $2,500 to $10,000 for a small business, 1 to 3 weeks, 15 to 20 hours of client time; agency setup $2,000 to $15,000 plus $500 to $5,000 a month; Palantir's model is a fixed-length, fixed-price pilot credited against the build. The research's own inference: first sale $2,500 to $7,500 fixed, then a $500 to $2,000 monthly retainer.

| Stage | Proposal | Why |
| --- | --- | --- |
| **First call** | free, 30 minutes: what the firm does, what worries it, what must not change | the services page already starts here |
| **Mapping and opportunity report** (fixed, about 2 weeks) | **$3,500 to $6,000**, credited against any project work within 60 days | inside the audit band; Fernhill-sized firms find five-figure annual leaks |
| **Implementation project** (per project) | fixed fee set from the project's measured value, **not more than about a quarter of the first-year value**; Fernhill's project 1 would be about £13,000 on a £53,000 year | ties the fee to a number the client already accepts |
| **Judging and upkeep** | **$500 to $1,500 a month**: the quarterly re-run (the report's own recommendation for the calculator), the evidence log, new cells | the retainer band from the research |
| **First three customers** | free or at cost, for the right to publish the report | S-188: "those first customers are the most valuable even if they don't pay a dime" |

These are placeholders to react to, not a market test.

## 4. Why it can win

- **Cited and rerunnable.** Every claim ties to a document line or interview quote; numbers come from scripts the client keeps; the client can carry on without us (Apache-2.0).
- **A judge nobody on the project can tune.** Rules fixed before the search, measurements taken outside, held-out cases, a log that cannot be quietly edited. This is what separates "we tuned your calculator" from "it is better on jobs it never saw" (p = 0.008 in the demo).
- **Cost to deliver.** The Fernhill run needed Claude Code on sonnet and no hand work (all 8 checks passed unattended). If a typical engagement is mostly agent time plus an interview and a review, delivery cost is small next to the price. **Not measured:** actual hours and Claude usage per engagement. Measure on the first real one.

## 5. Go to market

1. **Direct outreach to a narrow niche**, from public information about a firm (plan step 4: prospecting on public sources, giving a first opportunity list before a first call). The research's pattern: a scoped free audit that ends in one working result. Marketplace bidding competes with $15 to $30 an hour automators (UpHunt, Upwork jobs, Aug to Oct 2026); avoid it.
2. **The sample report** as the front door: the home page already links it.
3. **Two or three MSP partners**, offering the mapping as the service they cannot staff, with a referral share (proposal: 15 to 20% of the first engagement).
4. **Open-source credibility:** Morphogen's repository and the Fernhill run are public; one post showing the run beats any page of claims.

## 6. Money and costs (what is known)

- Revenue today: none. `funding.yaml` is all zeros; sponsor and Open Collective links are `#TBD`.
- Known costs: the owner's time; Claude subscription usage per engagement (unmeasured); Kaggle's free tier for experiments (30 GPU hours a week); hosting for the site (GitHub Pages).
- **Missing:** the owner's runway, minimum monthly income target, hours per week available, and any existing customer or prospect. The plan cannot size the business without them.

## 7. Risks

- **Only a made-up firm so far.** The largest risk and the cheapest to fix: one real engagement.
- **Delivery quality without the owner.** The unattended Fernhill run passed its own checker; whether it holds on messy real material is untested.
- **Price anchoring on blog asking prices,** which disagree by two to four times; the research says no transacted price was found.
- **Scope drift.** Three offers sit in the repos (mapping, kernel pilots, hosted SaaS) plus the research. A launch with one offer is easier to explain and to deliver.
- **Data handling.** Client documents and interviews go through a model; the privacy doc (`substrate/docs/privacy.md`) and a plain consent line belong in the first contract. Not reviewed here.
- **MetaSoar's role.** Research, not a launch dependency. The manager work matters only if the manager is how engagements get run, which is not yet shown.

## 8. Ninety days (proposal)

| Weeks | Goal | Done when |
| --- | --- | --- |
| 1 to 2 | Launch blockers 1 to 4 in `docs/launch-checklist.md` | contact address live; site consistent with the one offer; tests green on a clean machine |
| 2 to 6 | Prospecting on three real firms; talk to each of the three or to MSPs | three lists; at least three first calls held |
| 4 to 10 | One real engagement, free or at cost | a report the firm lets us quote |
| 8 to 12 | Price and offer revised from what the calls said; first paid engagement | one invoice sent |

## 9. Decisions only the owner can make

1. Is the launch the mapping offer alone, or also the stack?
2. Name, domain, contact address.
3. Price band (section 3) and whether the first three are free.
4. Direct outreach, MSP channel, or both first.
5. How many hours a week, and what income by when.
6. What the owner's local notes already hold: prospects, conversations, earlier price thoughts. Send them over and this draft gets rewritten around them.
