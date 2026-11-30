from contextlib import redirect_stdout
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
