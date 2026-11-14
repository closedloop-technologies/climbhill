"""Local mechanics only: no live provider calls or spend."""

import asyncio
import io
import json
import shutil
import zipfile
from pathlib import Path

import pytest

pytest.importorskip(
    "toolshed.okf", reason="install local Toolshed Python package for cross-repo integration"
)
from toolshed.okf import open_registry, verify_export
from climbhill.mcp_app import DeepResearchService
from climbhill.providers import ProviderAdapter, ProviderOutput, ProviderRegistry, ProviderSpec
from climbhill.toolshed import persist_execution


class FixtureProvider(ProviderAdapter):
    async def run(self, runtime):
        if runtime.provider_id == "failed":
            raise RuntimeError("simulated failure")
        return ProviderOutput(
            text="# Finding\n\nAn uncertain fixture claim.",
            raw_payload={"opaque": {"extension": [1, 2]}},
            metadata={"model": "fixture", "usage": {"tokens": 3}},
            cost=0,
        )


def service(tmp_path):
    specs = [ProviderSpec(name, [], "fixture", []) for name in ("fixture", "failed")]
    return DeepResearchService(
        registry=ProviderRegistry(
            specs=specs, adapters={n: FixtureProvider() for n in ("fixture", "failed")}
        ),
        env={
            "DEEP_RESEARCH_OUTPUT_ROOT": str(tmp_path / "staging"),
            "TOOLSHED_OKF_ROOT": str(tmp_path / "registry"),
        },
    )


def test_service_receipts_round_trip_without_staging_and_derived_successor(tmp_path):
    app = service(tmp_path)
    first = asyncio.run(
        app.deep_research(
            question="Test integration",
            providers=["fixture", "failed"],
            execution_ref={
                "experiment_ref": {"id": "experiment-1"},
                "evaluation_ref": {"id": "evaluation-mechanics"},
            },
        )
    )
    assert first["status"] == "partial_success"
    assert first["persistence"]["status"] == "stored", first["persistence"]
    receipts = first["persistence"]["receipts"]
    assert set(receipts) == {"fixture", "aggregate"}
    original = {
        p.relative_to(first["run_dir"]).as_posix(): p.read_bytes()
        for p in Path(first["run_dir"]).rglob("*.md")
    }
    assert persist_execution(first, tmp_path / "registry")["receipts"] == receipts
    shutil.rmtree(first["run_dir"])
    store = open_registry(tmp_path / "registry")
    try:
        pin = receipts["aggregate"]
        archive, record = store.retrieve(pin["bundle_id"], pin["version"], "climbhill")
        assert verify_export(archive, record, store.key.public_key()) == pin
        request = record["request"]
        assert request["execution_ref"]["experiment_ref"]["id"] == "experiment-1"
        assert request["execution_ref"]["evaluation_ref"]["id"] == "evaluation-mechanics"
        assert request["provider_metadata"]["attempts"][1]["status"] == "failed"
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            assert "providers/failed/raw/error.json" in z.namelist()
            for path, raw in original.items():
                assert z.read(path) == raw
            for target in request["reference_map"].values():
                assert target in z.namelist()
            # The second experiment consumes verified pinned evidence from durable storage.
            consumed = z.read("providers/fixture/okf/report.md")
        assert b"uncertain fixture" in consumed
        second = asyncio.run(
            app.deep_research(
                question="Test integration",
                providers=["fixture"],
                execution_ref={
                    "experiment_ref": {"id": "experiment-2", "input_sha256": pin["artifact_sha256"]}
                },
                lineage=[
                    {
                        "relation": "derived_from",
                        "bundle_id": pin["bundle_id"],
                        "version": pin["version"],
                        "artifact_sha256": pin["artifact_sha256"],
                        "reason": "local mechanics evaluation",
                    }
                ],
            )
        )
        next_pin = second["persistence"]["receipts"]["aggregate"]
        assert next_pin["version"] != pin["version"]
        store.deprecate(
            pin["bundle_id"], pin["version"], "climbhill", "new experiment", next_pin["version"]
        )
        _, successor = store.retrieve(next_pin["bundle_id"], next_pin["version"], "climbhill")
        assert successor["request"]["lineage"][0]["artifact_sha256"] == pin["artifact_sha256"]
        _, old = store.retrieve(
            pin["bundle_id"], pin["version"], "climbhill", allow_deprecated=True
        )
        assert old["events"][-1]["successor"] == next_pin["version"]
    finally:
        store.close()


def test_failed_transfer_retains_outputs_and_retries_without_provider(tmp_path, monkeypatch):
    app = service(tmp_path)
    import toolshed.okf

    original = toolshed.okf.Registry.import_bundle
    attempts = 0

    def fail_second(self, request, archive):
        nonlocal attempts
        attempts += 1
        if attempts == 2:
            raise OSError("simulated lost connection")
        return original(self, request, archive)

    monkeypatch.setattr(toolshed.okf.Registry, "import_bundle", fail_second)
    result = asyncio.run(app.deep_research(question="Retry", providers=["fixture"]))
    assert result["persistence"]["status"] == "transfer_failed"
    outbox = Path(result["run_dir"]) / "toolshed-outbox"
    first_receipt = json.loads((outbox / "fixture" / "receipt.json").read_bytes())
    requests = {p: p.read_bytes() for p in outbox.rglob("request.json")}
    monkeypatch.setattr(toolshed.okf.Registry, "import_bundle", original)
    retry = persist_execution(result, tmp_path / "registry")
    assert retry["status"] == "stored"
    assert retry["receipts"]["fixture"] == first_receipt
    assert all(p.read_bytes() == raw for p, raw in requests.items())


def test_legacy_format_is_quarantined_and_missing_raw_dependency_fails(tmp_path):
    app = service(tmp_path)
    app.env.pop("TOOLSHED_OKF_ROOT")
    result = asyncio.run(app.deep_research(question="Legacy", providers=["fixture"]))
    assert result["persistence"]["status"] == "local_staging"
    index = Path(result["providers"][0]["okf_bundle_path"]) / "index.md"
    index.write_text("# Legacy index\n")
    imported = persist_execution(result, tmp_path / "registry")
    assert imported["status"] == "quarantined"
    assert imported["receipts"]["fixture"]["validation"]["declared_okf_version"] == "unknown"
    other = asyncio.run(app.deep_research(question="Missing raw", providers=["fixture"]))
    Path(other["providers"][0]["raw_output_path"]).unlink()
    with pytest.raises(ValueError, match="missing referenced"):
        persist_execution(other, tmp_path / "registry")
