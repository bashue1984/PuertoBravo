"""Pinned upstream merge audit; writes only a new, explicitly unvalidated branch."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

OURS = "60b3e22df410947b9c5292bc15debb6b3671310a"
BASE = "8997be45929d5e4efcd555d294079f4f308936e1"
THEIRS = "b1cda596969c685ee1b0a86905c169ebe12ce5fe"
DEST = "refs/heads/work/upstream186-raw-20261212"
UPSTREAM = "https://github.com/hxebolax/PuertoBravo.git"


def git(*args, data=None, env=None, check=True):
    r = subprocess.run(["git", *args], input=data, capture_output=True, env=env)
    if check and r.returncode:
        raise RuntimeError(r.stderr.decode("utf-8", "replace")[-3000:])
    return r


def text(*args):
    return git(*args).stdout.decode("utf-8").strip()


if os.environ.get("GITHUB_REPOSITORY") != "bashue1984/PuertoBravo":
    raise RuntimeError("Unexpected repository")
if git("ls-remote", "--exit-code", "--heads", "origin", DEST, check=False).returncode != 2:
    raise RuntimeError("Destination already exists or remote could not be checked")
for remote, sha in (("origin", OURS), (UPSTREAM, BASE), (UPSTREAM, THEIRS)):
    git("fetch", "--no-tags", "--depth=1", remote, sha)
    if text("rev-parse", sha + "^{commit}") != sha:
        raise RuntimeError("Pinned object mismatch")
r = git("merge-tree", "--write-tree", "--name-only", "-z", "--merge-base=" + BASE, OURS, THEIRS, check=False)
if r.returncode not in (0, 1):
    raise RuntimeError(r.stderr.decode("utf-8", "replace"))
parts = r.stdout.decode("utf-8").split("\0")
merge_tree = parts.pop(0).strip()
conflicts = []
if r.returncode:
    for path in parts:
        if not path:
            break
        conflicts.append(path)
changed = text("diff", "--name-only", BASE, THEIRS).splitlines()
report = {
    "status": "unvalidated merge audit; not a release",
    "base": BASE, "community": OURS, "published_upstream": THEIRS,
    "upstream_tag": "v1.8.6", "merge_tree": merge_tree,
    "conflicts": conflicts, "upstream_changed_paths": changed,
    "workflow_policy": "Keep community workflow files unchanged; no upstream code executed",
}
path = Path("upstream186-audit.json")
path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
with tempfile.TemporaryDirectory() as tmp:
    env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / "index"))
    git("read-tree", merge_tree, env=env)
    incoming = git("ls-tree", "-r", "--name-only", "-z", merge_tree, ".github/workflows").stdout
    if incoming:
        git("update-index", "--force-remove", "-z", "--stdin", data=incoming, env=env)
    original = git("ls-tree", "-r", "-z", OURS, ".github/workflows").stdout
    git("update-index", "-z", "--index-info", data=original, env=env)
    blob = text("hash-object", "-w", str(path))
    git("update-index", "--add", "--cacheinfo", "100644," + blob + ",docs/upstream186-merge-audit.json", env=env)
    tree = git("write-tree", env=env).stdout.decode().strip()
    git("config", "user.name", "Community build automation")
    git("config", "user.email", "actions@users.noreply.github.com")
    commit = git("commit-tree", tree, "-p", OURS, "-p", THEIRS,
        "-m", "Stage unvalidated published upstream merge for conflict review").stdout.decode().strip()
git("push", "origin", commit + ":" + DEST)
print(json.dumps({"branch": DEST, "commit": commit, "tree": tree, "conflicts": len(conflicts),
                  "upstream_changed_paths": len(changed)}, indent=2))
print("CONFLICT_PATHS")
print("\n".join(conflicts))
