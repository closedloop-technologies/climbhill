# Toolshed OKF producer

Toolshed now owns the provider runtime (GAP-103). Install its local Python package
into the same Python 3.11+ environment as ClimbHill, even when durable persistence
is disabled. ClimbHill delegates provider execution, then normalizes/aggregates
OKF and optionally transfers it into the registry:

```bash
python -m pip install -e /path/to/toolshed/packages/cli-py
export TOOLSHED_OKF_ROOT=/private/toolshed-registry
climbhill-mcp
```

Keep the registry outside research staging. This integration uses Toolshed's local
Python adapter, not a hosted API. Its local OS account is the trust boundary.
Without `TOOLSHED_OKF_ROOT`, existing callers retain local output behavior and the
execution summary explicitly reports `persistence.status: local_staging`.

The `deep_research` service and MCP tool accept optional `execution_ref` and
`lineage` objects. For example:

```json
{
  "execution_ref": {
    "experiment_ref": {"id": "experiment-42", "protocol_sha256": "..."},
    "evaluation_ref": {"id": "evaluation-42"}
  },
  "lineage": [{
    "relation": "derived_from",
    "bundle_id": "climbhill/research/.../aggregate",
    "version": "pinned-execution-version",
    "artifact_sha256": "64-character-sha256",
    "reason": "Follow-up experiment using pinned evidence"
  }]
}
```

The producer retains these references alongside the actual run ID, pinned request,
method version, source commit and implementation file hashes. Provider metadata,
failed attempts, timings and supplied costs survive; absent timestamps and cost
units remain unknown. It never serializes the provider environment.

Each successful provider bundle includes its raw files. The aggregate includes all
provider dependencies and failed-attempt evidence. A sidecar maps original local
paths to packaged members; original report bytes are not rewritten. New indexes
explicitly declare OKF 0.2. Legacy indexes without a declaration stay `unknown` and
quarantine; no version is inferred from filenames. Format/factual conformance is
not certified by transfer.

The summary's `persistence.receipts` contains pinned Toolshed identities, hashes,
validation results and retrieval references. `stored` means all transfers were
accepted; `quarantined` retains evidence without verified-use eligibility.
A research failure and a transfer failure are separate outcomes. Runs with no
successful bundles report `no_bundles` and retain their local failure evidence.

Exact requests, ZIPs and per-bundle receipts are staged under `toolshed-outbox/`.
This is retry state, not the registry. If a transfer fails, outputs stay available
and `persistence.status` becomes `transfer_failed`. Retry without calling providers:

```bash
python -m climbhill.toolshed /path/to/run --root /private/toolshed-registry
```

Prepared requests are reused byte-for-byte, including after partial success.
Changes require a new execution/version. Toolshed enforces producer-scoped retry
keys and rejects conflicts atomically. Do not delete staging until receipts have
been recorded and required artifacts can be retrieved.

## Local verification

From ClimbHill with the local Toolshed package installed:

```bash
python -m pytest tests/test_toolshed.py tests/test_mcp_app.py tests/test_mcp_server.py -q
```

The cross-repo tests use simulated providers. They prove provider/aggregate receipt
capture, raw dependency closure, retained experiment/evaluation references, retry
after partial transfer, private quarantine, and verified retrieval after deleting
staging. A second fixture experiment records a pinned input and a retrievable
successor. They do not prove live-provider quality, cost or scientific conclusions;
the named live GAP-105 evaluation remains separate.

The `research` dependency extra declares Toolshed. Until these source changes
are released, install the sibling checkout directly as shown above. Existing
`climbhill.providers` imports delegate to Toolshed; no duplicate runtime remains.
