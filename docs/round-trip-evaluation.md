# Research-to-iteration Evaluation

`climbhill.round_trip_evaluation` runs a named, two-experiment evaluation of the
Toolshed integration. It performs one provider attempt per phase, with concurrency
one. The CLI sets a 30-second timeout for each selected-provider attempt. It does
not enforce a dollar cost cap; provider-reported costs/usage and unknown values
remain in the evidence. Fixture mode never makes a provider API call.

```bash
python -m climbhill.round_trip_evaluation --fixture \
  --question 'Check the research-to-iteration handoff.' \
  --evaluation-id EVAL-ROUND-TRIP-FIXTURE \
  --workspace /tmp/new-round-trip-workspace
```

Use a new workspace. The first execution writes provider and aggregate OKF bundles
and records immutable Toolshed receipts. The evaluator verifies the aggregate
archive with the registry's public key, then moves the original staging directory
to a retained-evidence location. The original reference paths are now unavailable.
The second experiment retrieves the pinned archive and explicitly selected provider
report from Toolshed, verifies signatures and hashes, and supplies the actual text
to its provider request. Its execution records the selected file hashes and actual
provider-question hash. A new version is stored and the prior version receives a
signed successor event. The named Evaluation records both experiments, provider
attempts/costs, input and successor pins, and retrievable lineage.

The workspace keeps `evaluation/evaluation.json`, both signed export records and
ZIP archives, and the input lifecycle history. `live_acceptance` is always
`not_proven_fixture_only` for fixture mode. Failed research/transfer/retrieval
writes a named failed Evaluation; it does not produce a live pass.

For a live evaluation, load credentials from the documented external source and
use `--live --provider PROVIDER` instead of `--fixture`. This makes two real
requests and may incur provider charges. Missing credentials stop CLI preflight
before any request. No live evaluation is claimed until its actual evidence exists.

## Pinned input in ordinary research

The service and MCP `deep_research` tool accept an optional `input_bundle`:

```json
{
  "bundle_id": "climbhill/research/.../aggregate",
  "version": "exact-execution-version",
  "artifact_sha256": "64-character-sha256",
  "paths": ["providers/deep-research-tavily/okf/report.md"]
}
```

Configure `TOOLSHED_OKF_ROOT`. Paths must name existing UTF-8 members and their
combined context must not exceed 16,000 bytes. Missing files, incorrect hashes,
private denial, quarantine or deprecated input stop before a provider call.
No silent truncation or alias resolution occurs. Original query identity remains
stable so the follow-up is a new version of the logical bundle. Exact consumed
hashes and `derived_from` lineage are recorded automatically; callers need not
assert consumption manually. Source material is labeled as quoted evidence in
the provider request.

Local tests in `tests/test_round_trip_evaluation.py` verify actual source text in
the second provider request, failure-before-call for bad pins, and retained named
failure evidence. They complement the existing provider/OKF/MCP tests.
