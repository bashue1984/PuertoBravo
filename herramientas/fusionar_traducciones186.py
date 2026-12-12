"""Merge disjoint translation keys from pinned published histories without resolving conflicts by preference."""
import json
import os
from pathlib import Path
import subprocess

BASE = "8997be45929d5e4efcd555d294079f4f308936e1"
OURS = "60b3e22df410947b9c5292bc15debb6b3671310a"
THEIRS = "b1cda596969c685ee1b0a86905c169ebe12ce5fe"
START = "b7ed126914627acdf1f71d7f78d632484b724411"
DEST = "refs/heads/work/upstream186-json-20261212"
FILES = [f"data/idiomas/{lang}/textos.json" for lang in ("en", "pl", "pt", "ru", "vi", "zh")]
FILES += [f"traduccion/{lang}/{lang}.json" for lang in ("en", "pl", "pt", "ru", "vi", "zh")]
FILES += ["traduccion/ru/correcciones.json", "traduccion/zh/correcciones.json", "traduccion/origen.json"]
MISSING = object()
conflicts = []


def git(*args, data=None, check=True):
    result = subprocess.run(["git", *args], input=data, capture_output=True)
    if check and result.returncode:
        raise RuntimeError(result.stderr.decode("utf-8", "replace")[-3000:])
    return result


def merge(b, o, t, path):
    if o == t:
        return o
    if o == b:
        return t
    if t == b:
        return o
    if b is MISSING and isinstance(o, dict) and isinstance(t, dict):
        b = {}
    if all(isinstance(x, dict) for x in (b, o, t)):
        out = {}
        for k in dict.fromkeys([*o, *t, *b]):
            value = merge(b.get(k, MISSING), o.get(k, MISSING), t.get(k, MISSING), path + [k])
            if value is not MISSING:
                out[k] = value
        return out
    conflicts.append({"path": path,
        "base": "<absent>" if b is MISSING else b,
        "community": "<absent>" if o is MISSING else o,
        "upstream": "<absent>" if t is MISSING else t})
    return o


if os.environ.get("GITHUB_REPOSITORY") != "bashue1984/PuertoBravo":
    raise RuntimeError("Unexpected repository")
if git("ls-remote", "--exit-code", "--heads", "origin", DEST, check=False).returncode != 2:
    raise RuntimeError("Destination exists or remote check failed")
for remote, sha in (("origin", START), ("origin", OURS),
        ("https://github.com/hxebolax/PuertoBravo.git", BASE),
        ("https://github.com/hxebolax/PuertoBravo.git", THEIRS)):
    git("fetch", "--no-tags", "--depth=1", remote, sha)
results = {}
for path in FILES:
    versions = []
    for sha in (BASE, OURS, THEIRS):
        r = git("show", sha + ":" + path, check=False)
        versions.append(json.loads(r.stdout.decode("utf-8-sig")) if r.returncode == 0 else MISSING)
    results[path] = merge(*versions, [path])
report = {"base": BASE, "community": OURS, "upstream": THEIRS, "start": START,
          "files": FILES, "unresolved": conflicts}
Path("upstream186-json-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
dirty = {c["path"][0] for c in conflicts}
print(json.dumps({"unresolved": len(conflicts), "review_files": sorted(dirty)}, ensure_ascii=False))
git("checkout", "--detach", START)
for path, value in results.items():
    if path in dirty:
        continue
    if value is MISSING:
        raise RuntimeError("Unexpected complete file deletion")
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
Path("docs/upstream186-json-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
git("add", "--", *(p for p in FILES if p not in dirty), "docs/upstream186-json-report.json")
git("config", "user.name", "Community build automation")
git("config", "user.email", "actions@users.noreply.github.com")
git("commit", "-m", "Combine disjoint community and upstream translation keys")
commit = git("rev-parse", "HEAD").stdout.decode().strip()
git("push", "origin", commit + ":" + DEST)
print(json.dumps({"commit": commit, "branch": DEST, "merged_files": len(FILES) - len(dirty), "unresolved": len(conflicts)}))
