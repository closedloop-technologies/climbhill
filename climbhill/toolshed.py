"""Produce the frozen Toolshed import envelope without rewriting original OKF files.

Toolshed is an optional local dependency, loaded only when persistence is configured.
The outbox is retry state, not a durable registry. No provider environment is serialized.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import mimetypes
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

import yaml

METHOD = "climbhill-toolshed-producer/0.1"


def consume_pinned(root, pin):
    """Read exact, explicitly selected source bytes before another provider call."""
    from toolshed.okf import open_registry, verify_export, digest

    if not isinstance(pin, dict) or not isinstance(pin.get("paths"), list) or not pin["paths"]:
        raise ValueError("pinned input needs an explicit nonempty paths list")
    store = open_registry(Path(root))
    try:
        archive, record = store.retrieve(pin["bundle_id"], pin["version"], "climbhill")
        receipt = verify_export(archive, record, store.key.public_key())
        if receipt["artifact_sha256"] != pin["artifact_sha256"]:
            raise ValueError("pinned input digest mismatch")
        selected = {}
        hashes = {}
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            for path in pin["paths"]:
                raw = zipped.read(path)
                if sum(len(text.encode()) for text in selected.values()) + len(raw) > 16000:
                    raise ValueError("selected input exceeds the bounded 16000-byte context limit")
                selected[path] = raw.decode("utf-8")
                hashes[path] = digest(raw)
        reference = {
            "bundle_id": receipt["bundle_id"],
            "version": receipt["version"],
            "artifact_sha256": receipt["artifact_sha256"],
            "files": hashes,
        }
        return selected, reference
    finally:
        store.close()


def source_revision():
    root = Path(__file__).resolve().parents[1]
    from toolshed.okf import digest
    from toolshed import research, research_providers, research_worker

    result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True)
    return {
        "toolshed_runtime_sha256": {
            module.__name__: digest(Path(module.__file__).read_bytes())
            for module in (research, research_providers, research_worker)
        },
        "commit": result.stdout.strip() if result.returncode == 0 else None,
        "method": METHOD,
        "implementation_sha256": {
            name: digest((root / name).read_bytes())
            for name in ("climbhill/toolshed.py", "climbhill/okf.py", "climbhill/mcp_app.py")
        },
    }


def atomic_json(path, value):
    from toolshed.okf import canonical

    fd, tmp = tempfile.mkstemp(prefix=".pending-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(canonical(value))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def declared_version(bundle):
    text = (bundle / "index.md").read_text(encoding="utf-8")
    if text.startswith("---\n"):
        header = yaml.safe_load(text.split("---", 2)[1]) or {}
        return str(header.get("okf_version", "unknown"))
    return "unknown"


def prepare(summary, outbox, label, bundle, provider_results, execution_ref, lineage):
    from toolshed.okf import MAX_BYTES, MAX_FILES, VERSION, canonical, digest

    target = outbox / label
    if target.exists():
        return target  # Exact prior request/ZIP is the only valid retry.
    run_dir = Path(summary["run_dir"]).resolve()
    bundle = Path(bundle).resolve()
    payload = {}
    reference_map = {}
    sources = []

    def add_tree(directory):
        directory = Path(directory)
        if directory.is_symlink() or not directory.is_dir():
            raise ValueError("missing or unsafe bundle dependency")
        for file in sorted(directory.rglob("*")):
            if file.is_symlink():
                raise ValueError("symlink dependency refused")
            if file.is_dir():
                continue
            relative = file.resolve().relative_to(run_dir).as_posix()
            if not file.is_file() or file.stat().st_size > MAX_BYTES:
                raise ValueError("invalid or oversized dependency")
            payload[relative] = file.read_bytes()
            if len(payload) > MAX_FILES or sum(map(len, payload.values())) > MAX_BYTES:
                raise ValueError("dependency closure exceeds Toolshed limits")
            reference_map[str(file)] = relative
            reference_map[str(file.resolve())] = relative
        index = directory / "index.md"
        if index.is_file():
            reference_map[str(directory)] = index.resolve().relative_to(run_dir).as_posix()
            reference_map[str(directory.resolve())] = reference_map[str(directory)]

    add_tree(bundle)
    for provider in provider_results:
        provider_dir = run_dir / "providers" / provider["provider_id"]
        add_tree(provider_dir)  # Includes failed-attempt raw evidence and every provider concept.
        for field in ("okf_bundle_path", "raw_output_path"):
            original = provider.get(field)
            if original:
                file = Path(original)
                mapped = file / "index.md" if field == "okf_bundle_path" else file
                relative = mapped.resolve().relative_to(run_dir).as_posix()
                if relative not in payload:
                    raise ValueError("missing referenced provider evidence")
                reference_map[original] = relative
        for path, raw in payload.items():
            if path.startswith(f"providers/{provider['provider_id']}/raw/"):
                sources.append(
                    {
                        "id": path,
                        "path": path,
                        "original_locator": str(run_dir / path),
                        "sha256": digest(raw),
                        "observed_at": None,
                        "access_constraints": "private provider output; source-page retrieval not assessed",
                    }
                )
    payload["execution.json"] = canonical(
        {
            "execution_ref": execution_ref,
            "providers": provider_results,
            "question": summary["question"],
            "status": summary["status"],
        }
    )
    files = [
        {
            "path": path,
            "bytes": len(raw),
            "sha256": digest(raw),
            "media_type": mimetypes.guess_type(path)[0] or "application/octet-stream",
            "role": (
                "source"
                if "/raw/" in path
                else "metadata" if path == "execution.json" else "concept"
            ),
        }
        for path, raw in sorted(payload.items())
    ]
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path, raw in sorted(payload.items()):
            entry = zipfile.ZipInfo(path, date_time=(1980, 1, 1, 0, 0, 0))
            entry.external_attr = 0o100600 << 16
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, raw)
    archive = output.getvalue()
    question_id = digest(summary["question"].encode())[:24]
    bundle_id = f"climbhill/research/{question_id}/{label}"
    version = run_dir.name
    request = {
        "contract_version": VERSION,
        "artifact_type": "okf-bundle",
        "producer": "climbhill",
        "bundle_id": bundle_id,
        "version": version,
        "okf_version": declared_version(bundle),
        "execution_ref": execution_ref,
        "files": files,
        "artifact_sha256": digest(archive),
        "file_manifest_sha256": digest(canonical(files)),
        "file_manifest_base64": base64.b64encode(canonical(files)).decode(),
        "sources": sources,
        "derivations": [
            {
                "outputs": [f["path"] for f in files if f["role"] == "concept"],
                "sources": [s["id"] for s in sources],
                "method": METHOD,
                "inference_status": "mechanical_normalization",
                "uncertainty": "not independently evaluated",
            }
        ],
        "provider_metadata": {
            "attempts": provider_results,
            "cost_unit": "unknown_unless_provider_declares",
        },
        "execution_status": (
            "partial" if summary["status"] == "partial_success" else summary["status"]
        ),
        "validation": {
            "validator": METHOD,
            "scope": "packaging",
            "result": "not_assessed",
            "report_ref": "execution.json",
        },
        "privacy": {
            "visibility": "private",
            "allowed_recipients": [],
            "retention": "until_owner_deletion",
            "publication": "prohibited",
        },
        "lineage": lineage,
        "reference_map": reference_map,
        "idempotency_key": f"{bundle_id}@{version}",
    }
    # A directory rename makes request + archive visible together after a crash.
    with tempfile.TemporaryDirectory(prefix=".prepare-", dir=outbox) as temp:
        stage = Path(temp) / "bundle"
        stage.mkdir(mode=0o700)
        (stage / "request.json").write_bytes(canonical(request))
        (stage / "artifact.zip").write_bytes(archive)
        stage.rename(target)
    return target


def persist_execution(summary, root, execution_ref=None, lineage=None):
    """Persist all successful provider bundles and aggregate; retain failed attempts."""
    from toolshed.okf import open_registry

    run_dir = Path(summary["run_dir"])
    if Path(root).expanduser().resolve().is_relative_to(run_dir.resolve()):
        raise ValueError("Toolshed registry must be outside the execution staging directory")
    outbox = run_dir / "toolshed-outbox"
    outbox.mkdir(exist_ok=True, mode=0o700)
    execution = {
        "id": run_dir.name,
        "protocol": METHOD,
        "source": source_revision(),
        "request": {
            "question": summary["question"],
            "providers": [p["provider_id"] for p in summary["providers"]],
        },
        "experiment_ref": None,
        "evaluation_ref": None,
        **(execution_ref or {}),
    }
    receipts = {}
    store = open_registry(Path(root))
    try:
        artifacts = [
            (p["provider_id"], p["okf_bundle_path"], [p])
            for p in summary["providers"]
            if p.get("okf_bundle_path")
        ]
        if summary.get("aggregate_okf_bundle_path"):
            artifacts.append(
                ("aggregate", summary["aggregate_okf_bundle_path"], summary["providers"])
            )
        for label, bundle, providers in artifacts:
            inputs = list(lineage or [])
            if label == "aggregate":
                inputs += [
                    {
                        "relation": "derived_from",
                        "bundle_id": r["bundle_id"],
                        "version": r["version"],
                        "artifact_sha256": r["artifact_sha256"],
                        "reason": "mechanical aggregation",
                    }
                    for r in receipts.values()
                ]
            prepared = prepare(summary, outbox, label, bundle, providers, execution, inputs)
            request = json.loads((prepared / "request.json").read_bytes())
            receipt = store.import_bundle(request, (prepared / "artifact.zip").read_bytes())
            atomic_json(prepared / "receipt.json", receipt)
            receipts[label] = receipt
        result = {
            "status": (
                "stored"
                if receipts and all(r["status"] == "accepted" for r in receipts.values())
                else "quarantined" if receipts else "no_bundles"
            ),
            "registry": str(store.root),
            "receipts": receipts,
        }
        atomic_json(outbox / "transfer.json", result)
        return result
    finally:
        store.close()


def main():
    parser = argparse.ArgumentParser(
        description="Retry a completed research execution's Toolshed transfer without rerunning providers."
    )
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    summary = json.loads((args.run_dir / "summary.json").read_bytes())
    result = persist_execution(
        summary, args.root, summary.get("execution_ref"), summary.get("lineage")
    )
    summary["persistence"] = result
    atomic_json(args.run_dir / "summary.json", summary)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
