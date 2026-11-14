import asyncio
import copy
import json
from pathlib import Path

import pytest

pytest.importorskip("toolshed.okf")
from toolshed.okf import digest
from climbhill.mcp_app import DeepResearchService
from climbhill.providers import ProviderAdapter, ProviderOutput, ProviderRegistry, ProviderSpec
from climbhill.round_trip_evaluation import evaluate


class RecordingProvider(ProviderAdapter):
    def __init__(self):
        self.questions = []

    async def run(self, runtime):
        self.questions.append(runtime.question)
        return ProviderOutput(
            text="# Report\n\nPINNED_SOURCE_EVIDENCE", metadata={"mode": "fixture"}, cost=0
        )


def make_service(tmp_path):
    adapter = RecordingProvider()
    service = DeepResearchService(
        ProviderRegistry([ProviderSpec("fixture", [], "fixture", [])], {"fixture": adapter}),
        env={
            "TOOLSHED_OKF_ROOT": str(tmp_path / "registry"),
            "DEEP_RESEARCH_OUTPUT_ROOT": str(tmp_path / "staging"),
        },
    )
    return service, adapter


def test_named_evaluation_supplies_verified_bytes_to_second_experiment(tmp_path):
    service, adapter = make_service(tmp_path)
    report = asyncio.run(
        evaluate(
            service,
            question="Evaluate iteration",
            provider="fixture",
            evaluation_dir=tmp_path / "evaluation",
            evaluation_id="EVAL-ROUND-TRIP-FIXTURE",
        )
    )
    assert report["status"] == "passed", report
    assert report["live_acceptance"] == "not_proven_fixture_only"
    assert len(adapter.questions) == 2
    assert "PINNED_SOURCE_EVIDENCE" not in adapter.questions[0]
    assert "PINNED_SOURCE_EVIDENCE" in adapter.questions[1]
    assert all(report["criteria"].values())
    assert report["input"]["version"] != report["successor"]["version"]
    second = json.loads((tmp_path / "evaluation/phase-2.json").read_bytes())
    ref = second["request"]["execution_ref"]
    assert ref["provider_question_sha256"] == digest(adapter.questions[1].encode())
    assert ref["evaluation_ref"]["id"] == report["id"]
    for name, expected in report["evidence_files"].items():
        assert digest((tmp_path / "evaluation" / name).read_bytes()) == expected


def test_bad_pin_fails_before_second_provider_call(tmp_path):
    service, adapter = make_service(tmp_path)
    first = asyncio.run(service.deep_research(question="First", providers=["fixture"]))
    pin = first["persistence"]["receipts"]["aggregate"]
    bad = {k: pin[k] for k in ("bundle_id", "version", "artifact_sha256")}
    bad.update(artifact_sha256="0" * 64, paths=["providers/fixture/okf/report.md"])
    result = asyncio.run(
        service.deep_research(question="Second", providers=["fixture"], input_bundle=bad)
    )
    assert result["status"] == "invalid_input"
    assert len(adapter.questions) == 1
    bad["artifact_sha256"] = pin["artifact_sha256"]
    bad["paths"] = ["absent.md"]
    result = asyncio.run(
        service.deep_research(question="Second", providers=["fixture"], input_bundle=bad)
    )
    assert result["status"] == "invalid_input"
    assert len(adapter.questions) == 1


def test_failed_evaluation_retains_named_failure_without_live_pass(tmp_path):
    service, adapter = make_service(tmp_path)
    report = asyncio.run(
        evaluate(
            service,
            question="Fixture",
            provider="unknown",
            evaluation_dir=tmp_path / "evaluation",
            evaluation_id="EVAL-FAILED",
        )
    )
    assert report["status"] == "failed"
    assert report["live_acceptance"] == "not_proven"
    assert not adapter.questions
    assert json.loads((tmp_path / "evaluation/evaluation.json").read_bytes())["status"] == "failed"
