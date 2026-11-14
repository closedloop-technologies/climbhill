"""Named research-to-iteration Evaluation. Fixture mechanics and live proof stay distinct."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
import shutil

from toolshed.okf import canonical, digest, open_registry, verify_export
from .mcp_app import DeepResearchService
from .providers import ProviderRegistry, ProviderSpec, StaticProviderAdapter
from .toolshed import atomic_json

PROTOCOL = "climbhill-toolshed-round-trip/0.1"


async def evaluate(service, *, question, provider, evaluation_dir, evaluation_id, mode="fixture"):
    """Two attempts total; preserve receipts/evidence and stop immediately on failure."""
    evaluation_dir = Path(evaluation_dir)
    evaluation_dir.mkdir(parents=True, mode=0o700, exist_ok=False)
    report_path = evaluation_dir / "evaluation.json"
    report = {
        "id": evaluation_id,
        "protocol": PROTOCOL,
        "mode": mode,
        "status": "running",
        "live_acceptance": "not_proven",
        "attempts": [],
        "criteria": {},
        "question_sha256": digest(question.encode()),
        "provider": provider,
    }
    atomic_json(report_path, report)
    registry_root = Path(service.env["TOOLSHED_OKF_ROOT"])
    store = None
    try:
        for phase in (1, 2):
            kwargs = {}
            if phase == 2:
                kwargs["input_bundle"] = {**pin, "paths": paths}
            summary = await service.deep_research(
                question=question,
                providers=[provider],
                max_concurrency=1,
                execution_ref={
                    "experiment_ref": {"id": f"{evaluation_id}/experiment-{phase}"},
                    "evaluation_ref": {"id": evaluation_id, "protocol": PROTOCOL},
                },
                **kwargs,
            )
            report["attempts"].append(
                {
                    "phase": phase,
                    "status": summary["status"],
                    "providers": summary.get("providers", []),
                    "persistence": summary.get("persistence"),
                }
            )
            atomic_json(report_path, report)
            if summary.get("persistence", {}).get("status") != "stored":
                raise ValueError("research or durable transfer did not complete")
            receipt = summary["persistence"]["receipts"]["aggregate"]
            if store is None:
                store = open_registry(registry_root)
            archive, record = store.retrieve(receipt["bundle_id"], receipt["version"], "climbhill")
            verify_export(archive, record, store.key.public_key())
            (evaluation_dir / f"phase-{phase}.zip").write_bytes(archive)
            atomic_json(evaluation_dir / f"phase-{phase}.json", record)
            report["criteria"][f"phase_{phase}_verified_retrieval"] = True
            if phase == 1:
                pin = {k: receipt[k] for k in ("bundle_id", "version", "artifact_sha256")}
                paths = [
                    f["path"]
                    for f in record["request"]["files"]
                    if f["path"].endswith("/okf/report.md")
                ]
                if len(paths) != 1:
                    raise ValueError("expected one explicitly selected provider report")
                run_dir = Path(summary["run_dir"])
                retained = evaluation_dir / "retained-first-staging"
                shutil.move(str(run_dir), retained)
                if run_dir.exists():
                    raise ValueError("original staging is still available")
                report["criteria"]["original_staging_unavailable"] = True
                report["input"] = pin
                report["selected_input_paths"] = paths
            else:
                consumed = record["request"]["execution_ref"].get("consumed_input")
                if not consumed or consumed["artifact_sha256"] != pin["artifact_sha256"]:
                    raise ValueError("second execution did not record consumed pinned bytes")
                if receipt["bundle_id"] != pin["bundle_id"] or receipt["version"] == pin["version"]:
                    raise ValueError("successor must be a new version of the logical bundle")
                report["criteria"]["pinned_input_consumed"] = True
                store.deprecate(
                    pin["bundle_id"],
                    pin["version"],
                    "climbhill",
                    f"Derived experiment in Evaluation {evaluation_id}",
                    receipt["version"],
                )
                _, historical = store.retrieve(
                    pin["bundle_id"], pin["version"], "climbhill", allow_deprecated=True
                )
                atomic_json(evaluation_dir / "input-history.json", historical)
                report["criteria"]["successor_retrievable_with_history"] = (
                    historical["events"][-1]["successor"] == receipt["version"]
                )
                report["successor"] = {
                    k: receipt[k] for k in ("bundle_id", "version", "artifact_sha256")
                }
                report["consumed_input"] = consumed
        report["status"] = "passed"
        report["live_acceptance"] = "proven" if mode == "live" else "not_proven_fixture_only"
    except Exception as exc:
        report["status"] = "failed"
        report["error"] = type(exc).__name__
    finally:
        if store is not None:
            store.close()
        report["evidence_files"] = {
            p.name: digest(p.read_bytes())
            for p in evaluation_dir.iterdir()
            if p.is_file() and p != report_path
        }
        atomic_json(report_path, report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--fixture", action="store_true")
    mode.add_argument("--live", action="store_true")
    parser.add_argument("--provider", default="deep-research-tavily")
    parser.add_argument("--question", required=True)
    parser.add_argument("--evaluation-id", required=True)
    parser.add_argument("--workspace", type=Path, required=True)
    args = parser.parse_args()
    from .providers import environment

    env = dict(environment()) if args.live else {}
    env.update(
        TOOLSHED_OKF_ROOT=str(args.workspace / "registry"),
        DEEP_RESEARCH_OUTPUT_ROOT=str(args.workspace / "staging"),
        DEEP_RESEARCH_TIMEOUT_SECONDS="30",
    )
    if args.fixture:
        provider = "fixture-round-trip"
        registry = ProviderRegistry(
            [ProviderSpec(provider, [], "fixture", [])],
            {
                provider: StaticProviderAdapter(
                    "# Fixture\n\nThis is simulated evidence, not research.",
                    metadata={"execution_mode": "fixture"},
                    cost=0,
                )
            },
        )
    else:
        registry = ProviderRegistry()
        provider = registry.resolve(args.provider)
        if not provider:
            parser.error("unknown provider")
        env[f'{provider.upper().replace("-", "_")}_TIMEOUT_SECONDS'] = "30"
        # Refuse before creating an Evaluation or contacting a provider when keys are absent.
        service = DeepResearchService(registry, env=env)
        error = service._validate_provider_configuration([provider])
        if error:
            print(json.dumps(error, indent=2))
            return 2
    service = DeepResearchService(registry, env=env)
    report = asyncio.run(
        evaluate(
            service,
            question=args.question,
            provider=provider,
            evaluation_dir=args.workspace / "evaluation",
            evaluation_id=args.evaluation_id,
            mode="live" if args.live else "fixture",
        )
    )
    print(
        json.dumps(
            {
                "id": report["id"],
                "status": report["status"],
                "live_acceptance": report["live_acceptance"],
                "report": str(args.workspace / "evaluation/evaluation.json"),
            },
            indent=2,
        )
    )
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
