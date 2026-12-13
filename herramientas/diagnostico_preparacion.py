"""Diagnóstico aislado de preparación, sin publicar ni firmar."""
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback
import urllib.request
import zipfile
SOURCE = "482b0ea853ded5c78a8e4d43b587daafdfa97448"
RUN = "49070773791"
ARTIFACT = "16658817075"
DIGEST = "5776aeb752e0990ec5742b0e5426d0e2549fbce4a671b5e8b00d11b720a32ad0"
SIZE = 1217308609
root = Path(sys.argv[1]).resolve()
candidate = Path(sys.argv[2]).resolve()
output = Path(sys.argv[3]).resolve()
report_path = Path(sys.argv[4]).resolve()
report = {"source_sha": SOURCE, "run_id": RUN, "artifact_id": ARTIFACT,
          "published": False, "signed": False, "stages": []}
sys.path.insert(0, str(root))
from herramientas import preparar_release as P
from herramientas import verificar_release as V

def emit(value):
    print(json.dumps(value, ensure_ascii=True), flush=True)

def record(stage):
    report["stages"].append(stage)
    emit({"stage": stage})

def source_location(path):
    for base, prefix in ((root, ""), (Path(__file__).resolve().parents[1], "diagnostic/")):
        if path.is_relative_to(base):
            return prefix + str(path.relative_to(base)).replace("\\", "/")
    return None


def fixed_reason(frame):
    path = Path(frame.filename)
    if source_location(path) is None:
        return None
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Raise) and node.lineno <= frame.lineno <= node.end_lineno:
            call = node.exc
            if isinstance(call, ast.Call) and call.args:
                text = call.args[0]
                while isinstance(text, ast.BinOp) and isinstance(text.op, ast.Add):
                    text = text.left
                if isinstance(text, ast.Constant) and isinstance(text.value, str):
                    return text.value
    return None

def wrap(module, name):
    original = getattr(module, name)
    def call(*args, **kwargs):
        record(module.__name__ + "." + name)
        return original(*args, **kwargs)
    setattr(module, name, call)

def baseline_evidence():
    name = V.COMPONENT_BASE
    committed = (root / name).read_bytes()
    with zipfile.ZipFile(candidate) as archive:
        bundled = archive.read("PuertoBravo/" + name)
    result = {"source_sha256": hashlib.sha256(committed).hexdigest(),
              "runtime_sha256": hashlib.sha256(bundled).hexdigest(),
              "source_bytes": len(committed), "runtime_bytes": len(bundled)}
    left, right = json.loads(committed), json.loads(bundled)
    result["top_level_keys"] = {"source": sorted(left), "runtime": sorted(right)}
    result["equal_json"] = left == right
    report["component_baseline"] = result
    emit({"component_baseline": result})

try:
    record("authenticate_exact_inputs")
    assert subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip() == SOURCE
    assert not subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=all"], cwd=root).strip()
    assert candidate.name == "PuertoBravo-candidate-" + SOURCE + ".zip"
    assert candidate.stat().st_size == SIZE
    assert P.C.digest(candidate) == DIGEST
    request = urllib.request.Request(
        "https://api.github.com/repos/bashue1984/PuertoBravo/actions/artifacts/" + ARTIFACT,
        headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                 "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
    with urllib.request.urlopen(request, timeout=60) as response:
        metadata = json.load(response)
    assert str(metadata["id"]) == ARTIFACT and metadata["size_in_bytes"] == SIZE
    assert metadata["name"] == candidate.name and metadata["digest"] == "sha256:" + DIGEST
    assert metadata["expired"] is False
    assert str(metadata["workflow_run"]["id"]) == RUN and metadata["workflow_run"]["head_sha"] == SOURCE
    del metadata, request
    if "--repaired" in sys.argv[5:]:
        helper = Path(__file__).resolve().with_name("preparar_release.py")
        spec = importlib.util.spec_from_file_location("repaired_preparation", helper)
        repaired = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(repaired)
        P = repaired
        report["diagnostic_rehearsal_only"] = True
        report["helper_sha256"] = P.C.digest(helper)
        report["helper_source_sha"] = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=helper.parent, text=True).strip()
        emit({"diagnostic_rehearsal_only": True, "helper_sha256": report["helper_sha256"]})
    tracked = V.git(root, "ls-tree", "-r", "--name-only", SOURCE).decode("utf-8").splitlines()
    private_paths = [name for name in tracked if V.private(name)]
    emit({"tracked_private_paths": private_paths[:50], "count": len(private_paths)})
    for module, names in ((V, ("checkout", "verify")), (P, ("source_zip", "runtime_zip", "check_zip"))):
        for name in names:
            wrap(module, name)
    result = P.prepare(root, candidate, output, candidate_sha256=DIGEST,
                       source_sha=SOURCE, run_id=RUN, run_attempt="1", previous_version="1.8.5.8",
                       notes=(root / "docs/manual-release-1.8.6.1.md").read_text(encoding="utf-8"))
    report["passed"] = True
    report["assets"] = result["assets"]
    emit({"passed": True, "assets": result["assets"]})
except Exception as error:
    frames = traceback.extract_tb(error.__traceback__)
    report["passed"] = False
    report["error_type"] = type(error).__name__
    report["trace"] = [{"file": source_location(Path(f.filename)),
                        "line": f.lineno, "function": f.name, "fixed_reason": fixed_reason(f)}
                       for f in frames if source_location(Path(f.filename)) is not None]
    emit({k: report[k] for k in ("passed", "error_type", "trace")})
    if candidate.is_file():
        baseline_evidence()
finally:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
sys.exit(0 if report.get("passed") else 1)
