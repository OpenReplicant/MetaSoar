# Experiment registry prototype

Step 1 of `docs/experiment-registry-on-kernel.md`: `docs/experiments.md` into a running Knowledge Kernel as experiment entities,
plus the pure registration-order checks and paired verdict that a kernel module would call.

- `registry/encode.py`: the register's rows to change-set ops (`add_entity` + 5 claims each: `rdf:type prov:Plan`, `dcterms:title`,
  `dcterms:description`, the falsifier as a `dcterms:description` qualified `dcterms:type urn:kk:exp-part:falsifier`,
  `dcterms:type "status: ..."`), each citing the row by `line=N` in the stored register artifact.
- `registry/load.py`: submits it as one change set keyed by the register's hash (running it again returns the same change set).
- `registry/verdict.py`: `check_order` (registered and approved before the trial; same commit, item set and decision rule;
  a falsifier present; results paired) and `verdict` (paired bootstrap against the registered bar), and `verdict_ops`
  (the verdict claim and `cito:supports` or `cito:refutes` toward the experiment). Not wired to the kernel yet.
- `tests/`: `python3 -m unittest discover -s tests` (6 tests, no kernel needed).

## Run against a kernel (2026-11-29, a sandbox with Docker and a TLS-intercepting proxy)

    git clone https://github.com/OpenReplicant/kernel && cd kernel && python3 -m venv /tmp/kk && /tmp/kk/bin/pip install -e .
    docker build --network=host --build-arg HTTPS_PROXY=$HTTPS_PROXY --secret id=ca,src=$CA -t knowledge-kernel:local .   # only behind a proxy
    docker pull ghcr.io/openreplicant/kernel-postgres:e4ed8e2 && docker tag ghcr.io/openreplicant/kernel-postgres:e4ed8e2 knowledge-kernel-db
    docker tag knowledge-kernel:local knowledge-kernel-kernel
    docker compose -f deploy/compose.yaml --env-file deploy/.env up -d --no-build --wait db kernel caddy
    docker compose -f deploy/compose.yaml --env-file deploy/.env run --rm init kk agent add exp2     # prints its database_url once
    DATABASE_URL=postgresql://agent_exp2:...@localhost:5432/kk PYTHONPATH=trials/experiment-registry \
      /tmp/kk/bin/python -m registry.load docs/experiments.md --agent urn:kk:agent:exp2

(`deploy/.env` is made by `kk up` on its first run; `kk up` itself failed here at its image build, see below.)

First result: 30 experiments, 180 ops, applied by the SHACL validator (0 schema errors, 0 shape violations); 150 claims stored; a second run
returned the same change set. The first attempt was rejected by the kernel: `skos:note` "is not a known term" (the kernel's SKOS
subset lacks it), so the status moved to `dcterms:type "status: ..."`, as `encoder-morphogen` does for verdicts.

## Found on the way (for `docs/launch-checklist.md`)

- The kernel images are not published at the `0.1.0` tag that the README, `docs/release-notes/v0.1.0.md` and Substrate's pins name:
  `ghcr.io/openreplicant/kernel` and `kernel-postgres` list only `main` and commit-hash tags (`e4ed8e2`, the tested commit, among them).
  `docker pull ...:0.1.0` fails with "not found".
- `kk up` builds its image without the host's proxy, so it fails behind one (pip finds no packages); `KK_BUILD_CA` covers the CA,
  not the network. The compose file builds the Postgres image from source (apt, git clones), which also fails behind a proxy.

## The order checks as a kernel verifier (2026-11-29)

The kernel has one `shape-validator` slot (SHACL, cardinality one), which cannot compare claims across change sets, so the order checks are a
`verifier` module (slot contract: claim to supported, refuted or inconclusive, never by the claim's own producer; the kernel refuses a
verification by the producer's own module). A trial can therefore be recorded at any time; whether it counts is a verification.

- `registry/register.py`: commit, item set and rule on the experiment, submitted in the **review lane**: it stays `awaiting_review` until a person approves it (`kk review approve ID`).
- `registry/trial.py`: a trial's commit, item set, rule, per-item results (an artifact) and its claimed outcome, by a separate agent.
- `registry/verify.py` + `migration.sql`: the verifier, with its own login. It recomputes the outcome from the stored results and checks the registration.
  `migration.sql` adds `api.change_set_decisions` (lane, whether a person decided, when applied), because a plain agent sees only its own change sets.

Run on the local kernel with the register loaded (E-21 to E-23 among 30 experiments), 43 made-up paired items:

| Trial | What happened | Verifier said |
| --- | --- | --- |
| E-22 #1, #2 | run before the registration was approved | inconclusive while the registration waited; refuted once approved (registered after the trial; #2 also a different commit) |
| E-21 #1 | no registration at all | inconclusive: no registered commit, item set and rule |
| E-22 #5 | after approval, same commit, items and rule | **supported**, difference +0.186, interval 0.070 to 0.302 |
| E-22 #3, #4 | after approval | refuted, but for "not approved": that was a defect of mine (the verifier could not see the approval; fixed by the view). #3 should have been supported, #4 refuted for its commit. The verifications are append-only, so the record keeps the wrong ones |

Known gaps: an unregistered trial is re-verified (inconclusive) on every pass; the verifier is run by hand, not woken by `NOTIFY`; the
only decision rule is the paired bootstrap, and the registered rule's name is checked, not its code; the claim's belief stays 0.5 because
`belief-corroboration` has no `cito:supports` link from the verification yet; the approval is a person's decision, not a check that the
approver read the falsifier.
