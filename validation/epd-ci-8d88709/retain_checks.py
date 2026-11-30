"""Retain sanitized, revision-bound validation outside the PR source branch."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import xml.etree.ElementTree as ET


raw = Path(__file__).parent
built = Path("<work>")
destination = Path("C:/p506v8/validation/epd-ci-8d88709")
destination.mkdir(parents=True, exist_ok=False)
replacements = [
    ("<head-checkout>", "<head-checkout>"),
    ("<validation>", "<validation>"),
    ("<base-checkout>", "<base-checkout>"),
    ("<first-build-work>", "<first-build-work>"),
    ("<work>", "<work>"),
    ("<before-fix-test-temp>", "<before-fix-test-temp>"),
    ("<broad-test-temp>", "<broad-test-temp>"),
    ("<focused-test-temp>", "<focused-test-temp>"),
    ("<base-test-temp>", "<base-test-temp>"),
    ("<user-home>", "<user-home>"),
]


def redact(text):
    for source, label in replacements:
        for variant in (source, source.replace("/", "\\")):
            text = text.replace(json.dumps(variant)[1:-1], label).replace(variant, label)
    return text


def copy_text(source, name=None):
    text = redact(source.read_text(encoding="utf-8-sig"))
    if source.suffix == ".xml":
        text = re.sub(r'\s+hostname="[^"]*"', "", text)
    (destination / (name or source.name)).write_text(
        text, encoding="utf-8", newline="\n")


def junit(path):
    tree = ET.parse(path)
    suites = list(tree.getroot().iter("testsuite"))
    return {**{field: sum(int(s.get(field, 0)) for s in suites)
               for field in ("tests", "failures", "errors", "skipped")},
            "failed_nodes": sorted(
                case.get("classname", "") + "::" + re.sub(r"\s+", " ", case.get("name", ""))
                for case in tree.iter("testcase")
                if case.find("failure") is not None or case.find("error") is not None)}


focused = junit(raw / "targeted.xml")
unfiltered_focused = junit(raw / "focused.xml")
broad = junit(raw / "related.xml")
base_runs = {name: junit(raw / name) for name in (
    "base-platform.xml", "base-extra.xml", "base-mlx.xml")}
base_nodes = sorted({node for run in base_runs.values() for node in run["failed_nodes"]})
assert focused["failures"] == focused["errors"] == 0
assert sorted(set(broad["failed_nodes"])) == base_nodes
ruff = json.loads((raw / "ruff-comparison.json").read_text())
assert ruff["identical_diagnostics"]
for path in built.glob("*.log"):
    copy_text(path)
copy_text(built / "report.json", "clean-wheel-report.json")
copy_text(built / "epd_probe.py")
copy_text(built / "check_installed.py")
copy_text(raw / "verify_clean.py")
for name in ("targeted.xml", "targeted.log", "focused.xml", "focused.log", "related.xml",
             "related.log", "base-platform.xml", "base-platform.log", "base-extra.xml",
             "base-extra.log", "base-mlx.xml", "base-mlx.log", "before.xml", "before.log",
             "first-fixes.xml", "first-fixes.log",
             "generators.log", "ruff-comparison.json", "ruff-changed.log"):
    copy_text(raw / name)
for name in ("ruff-base.json", "ruff-head.json"):
    copy_text(raw / name)
copy_text(Path("<first-build-work>/build.log"), "first-build-path-limit.log")
copy_text(raw / "retain_checks.py")
for path in (built / "dist").iterdir():
    shutil.copyfile(path, destination / path.name)
summary = {
    "schema_version": 1,
    "head_sha": "8d887094a14bd345e17afdb5820e0ba43f44b518",
    "base_sha": "647d8691f056977cddca497d95e85c15856e6da7",
    "previous_pr_head": "65fe939df5f6c965e1f02321ea881b4022c8651f",
    "environment": {"platform": "Windows", "python": "3.14.6", "pytest": "9.0.3"},
    "targeted": focused, "unfiltered_targeted": unfiltered_focused,
    "targeted_deselection": "Seven Windows directory-rename failures reproduced on main; see unfiltered run and baseline comparison.",
    "broad_knowledge_and_apps": broad,
    "base_platform_comparison": base_runs,
    "same_failed_nodes_on_base_and_head": True,
    "ruff": ruff,
    "generator_checks": {"catalog_source_revision": "17f7adc21158f34dae1f2c4978505a9f707366b3",
                         "compiled_catalog_regenerated": True,
                         "compiled_catalog_check": 0, "skill_coverage_check": 0,
                         "searchspace_index_regenerated": True, "searchspace_index_check": 0},
    "changed_python_ruff_exit": 0, "git_diff_check_exit": 0,
    "installed_resource_count": 779,
    "installed_resource_inventory_sha256": "7b46950d07dbf129c3129cf8001d80f83602ad1f0b92ec676726f5653723e403",
    "clean_wheel_report": "clean-wheel-report.json",
    "unchanged_epd_case_sources": True,
    "new_agent_or_gpu_experiment": False,
    "limitations": [
        "Author-executed local checks, not independent reproduction.",
        "Linux Review CI Python 3.10/3.11 has not been rerun for this revision by this record.",
        "This broad selection is not the entire repository pytest suite.",
        "The broader selection reports 15 failures and 10 errors; all failing node IDs reproduce on the current main baseline.",
        "All 203 F811 Ruff diagnostics match current main; changed Python files pass.",
        "The first default sdist-to-wheel build hit Windows path length limits; retained separately.",
        "The successful retry built both sdist and wheel explicitly from the clean source checkout.",
        "Local paths have been replaced with labelled placeholders in retained text artifacts.",
        "Formal serving campaign acceptance remains INCONCLUSIVE."
    ]
}
(destination / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
manifest = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(destination.iterdir()) if p.is_file()}
(destination / "SHA256SUMS.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"focused": focused, "broad": broad, "files": len(manifest)}, indent=2))
