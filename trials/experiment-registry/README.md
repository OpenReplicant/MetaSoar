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
