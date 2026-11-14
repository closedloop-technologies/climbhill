# Research storage migration

Toolshed owns reusable OKF bundle versions. ClimbHill owns research execution and
recursive optimization records. The move of provider capabilities and durable
bundles does not move or delete benchmark results, Run/Attempt/Evaluation/Decision
records, policy, reports, or the existing ClimbHill execution database.

| Existing caller or record | Compatibility path |
| --- | --- |
| `climbhill.providers` imports | Delegation module exposes Toolshed's provider classes and adapters at the old import path. |
| `DeepResearchService.deep_research` | Existing question/providers/concurrency/event callback inputs remain; it delegates provider execution to Toolshed. |
| MCP `deep_research` | Existing inputs and output-path fields remain; execution references, lineage and pinned input are additive. |
| `run_dir`, `raw_output_path`, `okf_bundle_path`, `aggregate_okf_bundle_path` | Retained local paths are staging references. They are not durable bundle identities. |
| `persistence.status: local_staging` | Storage is unconfigured. Keep local evidence; configure Toolshed before relying on durable retrieval. |
| `persistence.status: stored` | Use the returned exact bundle/version/hash receipts for subsequent retrieval. |
| `transfer_failed` or `quarantined` | Keep local artifacts and retry/inspect; do not treat the transfer as accepted. |
| Benchmark results and recursive execution records | Remain in ClimbHill under their existing formats and owners. Bundle migration does not authorize cleanup. |

## Caller transition

1. Install this source checkout's sibling Toolshed Python package into the same
   Python 3.11+ environment. The ClimbHill `research` extra declares the dependency;
   use a direct local installation until these changes are released.
2. Keep existing provider imports and service calls, or adopt Toolshed's
   `ResearchService` directly if only raw provider execution is needed.
3. Set `TOOLSHED_OKF_ROOT` to a private location outside execution staging.
4. Continue recording the legacy paths for diagnostics, and record the new
   `persistence.receipts` as durable references.
5. Use `input_bundle` for a follow-up experiment; this retrieves and verifies
   selected source bytes rather than relying on an old local directory.
6. If transfer fails, retry the exact outbox through `python -m climbhill.toolshed`
   without rerunning the providers or changing an immutable request.

Python 3.10 research environments need a 3.11+ environment for Toolshed. The other
ClimbHill command dependencies are unchanged. No legacy path fields have a removal
date yet. Their use *as durable storage* is deprecated by this ownership contract;
local diagnostic/staging use remains supported.

See [toolshed-okf-producer.md](toolshed-okf-producer.md) for setup and retry commands
and [round-trip-evaluation.md](round-trip-evaluation.md) for verified consumption.

## Evidence preservation and retirement gate

Compatibility and local fixture checks run through the existing provider, service,
MCP, CLI and bundle tests. Existing benchmark files and recursive storage code are
fingerprinted in the portfolio's `CLIMBHILL_STORAGE_PRESERVATION.json` audit.
Tracked files are compared with the pre-migration commit; ignored result files
are inventoried as currently observed, not retroactively claimed unchanged.

There is no deletion or bulk relocation command in this migration. The named
fixture Evaluation relocates only its own newly created first execution for the
round-trip test. Existing results are unaffected. Documents describing SQLite as
a rebuildable index do not by themselves prove a safe deletion for every current
installation; retain the actual execution store through this bundle migration.

GAP-106 retirement is still gated by GAP-105's live Evaluation. The adapter and
transition path are available now; final retirement acceptance is not claimed
from fixture evidence. No archival, public release or evidence cleanup has been
performed.
