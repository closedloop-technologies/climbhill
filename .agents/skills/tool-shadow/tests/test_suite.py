from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[4]
SKILLS = (
    "tool-shadow",
    "progressive-fidelity-tool-routing",
    "tool-shadow-calibration",
)
RESOURCE_FILES = (
    "resources/strategies/tool-shadows/README.md",
    "resources/strategies/tool-shadows/CONTRACT.md",
    "resources/strategies/tool-shadows/ROUTING.md",
    "resources/strategies/tool-shadows/CALIBRATION.md",
    "resources/case-studies/geofield-bracket-tool-shadow.md",
)


def test_skill_frontmatter_and_mirrors() -> None:
    for name in SKILLS:
        canonical = ROOT / ".agents" / "skills" / name / "SKILL.md"
        mirror = ROOT / "skills" / name / "SKILL.md"
        assert canonical.exists(), canonical
        assert mirror.exists(), mirror
        content = canonical.read_text(encoding="utf-8")
        assert content.startswith("---\n")
        assert re.search(rf"^name:\s*{re.escape(name)}$", content, re.MULTILINE)
        assert re.search(r"^description:\s*\S.+$", content, re.MULTILINE)
        assert mirror.read_text(encoding="utf-8") == content


def test_strategy_resources_exist() -> None:
    for relative in RESOURCE_FILES:
        path = ROOT / relative
        assert path.exists(), path
        assert path.read_text(encoding="utf-8").strip()


def test_authority_and_uncertainty_boundaries_are_explicit() -> None:
    combined = "\n".join(
        (ROOT / ".agents" / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
        for name in SKILLS
    ).lower()
    assert "authority" in combined
    assert "uncertainty" in combined
    assert "authoritative" in combined
    assert "predicted" in combined
    assert "verified" in combined
    assert "observed" in combined


def test_benchmark_docs_only_registration() -> None:
    content = (ROOT / "benchmark" / "utils.py").read_text(encoding="utf-8")
    for name in SKILLS:
        assert f'"{name}"' in content
    assert content.count('"documentation_only": True') >= len(SKILLS) + 1


def test_tox_environment_registration() -> None:
    content = (ROOT / "tox.ini").read_text(encoding="utf-8")
    for name in SKILLS:
        assert re.search(rf"^\s+{re.escape(name)}$", content, re.MULTILINE)
    assert "[testenv:{tool-shadow,progressive-fidelity-tool-routing,tool-shadow-calibration}]" in content
