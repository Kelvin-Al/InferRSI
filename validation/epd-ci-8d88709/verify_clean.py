"""Build a committed revision and exercise its core wheel outside the checkout.

Usage: python verify_clean.py SOURCE_GIT FULL_SHA NEW_WORK_DIRECTORY
Logs and the report redact local paths; no credentials are collected.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys


source, revision, work_arg = sys.argv[1:]
work = Path(work_arg).resolve()
work.mkdir(parents=True, exist_ok=False)
checkout = work / "source"
builder = work / "builder"
installed = work / "installed"
report = {"schema_version": 1, "requested_revision": revision,
          "python": platform.python_version(), "platform": platform.system(),
          "scope": "Author-executed CPU/package validation; no GPU or efficacy rerun.",
          "commands": []}
env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
env.pop("PYTHONPATH", None)
(work / "tmp").mkdir()
env.update(TMP=str(work / "tmp"), TEMP=str(work / "tmp"))


def redact(text):
    for value, label in ((str(work), "<work>"), (source, "<source-git>"),
                         (str(Path.home()), "<user-home>")):
        text = text.replace(value, label).replace(value.replace("\\", "/"), label)
    return text


def run(name, args, *, cwd=work, environment=env):
    result = subprocess.run(list(map(str, args)), cwd=cwd, env=environment,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            encoding="utf-8", errors="replace")
    output = redact(result.stdout)
    (work / f"{name}.log").write_text(output, encoding="utf-8", newline="\n")
    report["commands"].append({"name": name, "argv": [redact(str(a)) for a in args],
                               "cwd": redact(str(cwd)), "exit_code": result.returncode,
                               "log": f"{name}.log"})
    (work / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"{name} failed: see {name}.log\n{output[-2000:]}")
    return result.stdout.strip()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def vpython(directory):
    return directory / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


run("clone", ["git", "-c", "core.longpaths=true", "clone", "--shared", "--no-checkout",
              source, checkout])
run("checkout", ["git", "checkout", "--detach", revision], cwd=checkout)
report["measured_revision"] = run("head", ["git", "rev-parse", "HEAD"], cwd=checkout)
assert report["measured_revision"] == revision
status = run("pre-build-status", ["git", "status", "--porcelain=v1", "--ignored"], cwd=checkout)
assert status == "", status
report["pre_build_status"] = status
paths = ["docs/searchspace-index.json", "tests/apps/test_knowledge_read_ranges.py",
         "tests/repository/check_installed.py",
         "src/inferrsi/knowledge/data/skill_library/_compiled/inputs.json",
         "src/inferrsi/knowledge/data/skill_library/_compiled/_provenance.json"]
report["committed_files"] = {}
for relative in paths:
    committed = subprocess.check_output(["git", "show", f"{revision}:{relative}"], cwd=checkout)
    current = (checkout / relative).read_bytes()
    assert committed == current
    report["committed_files"][relative] = hashlib.sha256(committed).hexdigest()

run("create-builder", [sys.executable, "-m", "venv", builder])
run("build-dependencies", [vpython(builder), "-m", "pip", "install", "build", "setuptools>=80",
                           "setuptools-scm>=8", "wheel"])
run("build-dependencies-freeze", [vpython(builder), "-m", "pip", "freeze", "--all"])
run("build", [vpython(builder), "-m", "build", "--no-isolation", "--sdist", "--wheel",
              "--outdir", work / "dist"],
    cwd=checkout)
wheel, = (work / "dist").glob("*.whl")
sdist, = (work / "dist").glob("*.tar.gz")
report["wheel"] = {"name": wheel.name, "sha256": digest(wheel)}
report["sdist"] = {"name": sdist.name, "sha256": digest(sdist)}
run("create-install-env", [sys.executable, "-m", "venv", installed])
run("install-core", [vpython(installed), "-m", "pip", "install", wheel])
run("installed-dependencies", [vpython(installed), "-m", "pip", "freeze", "--all"])
checker = work / "check_installed.py"
shutil.copyfile(checkout / "tests/repository/check_installed.py", checker)
install_env = dict(env, INFERRSI_CHECKOUT_RESOURCES=str(checkout / "src/inferrsi"),
                   INFERRSI_SESSION_LOCK_PROBE=str(checkout / "tests/harness/session_lock_probe.py"),
                   INFERRSI_PRE_CHANGE_SESSIONS=str(checkout / "tests/fixtures/optimization-session"))
run("installed-core-smoke", [vpython(installed), "-I", "-B", checker], environment=install_env)
probe = work / "epd_probe.py"
probe.write_text('''from contextlib import redirect_stdout
from hashlib import sha256
from importlib.resources import files
from io import StringIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile
import inferrsi
from inferrsi.apps.cli import main
from inferrsi.knowledge.knowledge_find import find, load_corpus
from inferrsi.knowledge.knowledge_operations import KnowledgeReader

checkout, wheel = map(Path, sys.argv[1:])
assert not Path(inferrsi.__file__).is_relative_to(checkout)
root = Path(files("inferrsi").joinpath("knowledge", "data", "skill_library"))
identity = "case.epd-cold-provisioning"
hits = find("EPD cold MMMU GPU allocation stage capacity", load_corpus(root), limit=5)["items"]
rank, hit = next((i, item) for i, item in enumerate(hits, 1) if item["id"] == identity)
output = StringIO()
with redirect_stdout(output):
    assert main(hit["read_args"]) == 0
opened = json.loads(output.getvalue())
bundle = KnowledgeReader(skill_root=root).read("checkout:" + identity)
assert opened["revision"] == bundle.revision and opened["id"] == identity
assert "## Position-balanced cold follow-up" in opened["content"]
relative = Path("inferrsi/knowledge/data/skill_library/casebooks/inference/inference-optimization-casebook/cases")
hashes = {}
with ZipFile(wheel) as archive:
    for name in ("epd-cold-provisioning.md", "epd-cold-provisioning.json"):
        rel = relative / name
        committed_checkout = (checkout / "src" / rel).read_bytes()
        assert committed_checkout == archive.read(rel.as_posix()) == (root / relative.relative_to("inferrsi/knowledge/data/skill_library") / name).read_bytes() == bundle.content[name]
        hashes[name] = sha256(committed_checkout).hexdigest()
print(json.dumps({"find_rank": rank, "case_id": identity, "bundle_revision": bundle.revision,
                  "opened_revision": opened["revision"], "resource_sha256": hashes,
                  "imported_package": str(inferrsi.__file__)}))
''', encoding="utf-8", newline="\n")
probe_output = run("installed-epd-find-read", [vpython(installed), "-I", "-B", probe, checkout, wheel])
report["installed_epd"] = json.loads(redact(probe_output))
report["result"] = "PASS"
(work / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"result": report["result"], "revision": revision,
                  "wheel": report["wheel"], "installed_epd": report["installed_epd"]}, indent=2))
