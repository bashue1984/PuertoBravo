"""Retira solo releases históricos expresamente inventariados, conservando el canal vivo.

No se ejecuta al importar ni como archivo suelto. El workflow de la rama de
limpieza carga este módulo y la configuración revisada del mismo commit.
"""
import hashlib
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

REPO = "bashue1984/PuertoBravo"
PREFIX = "/repos/" + REPO
API = "https://api.github.com"
OLD_TAGS = {"cheats-v1.8.5.5", "cheats-v1.8.5.3", "cheats-v1.8.5.2",
            "cheats-v1.8.5.1", "cheats-v1.8.3.3"}
STABLE_NAMES = {"version.json", "componentes.json", "comunidad.json",
                "phonon-model-q8-f5b769a942dab2a3.zip",
                "PuertoBravo-cheats-v1.8.5.1-musica.zip", "PuertoBravo-cheats-v1.8.5.1-radio.zip"}
CORE4 = "PuertoBravo-cheats-v1.8.5.4-windows-x64.zip"
FIELDS = ("id", "name", "size", "digest", "state", "browser_download_url")
RELEASE_FIELDS = ("id", "tag_name", "target_commitish", "draft", "prerelease")
HOSTS = {"github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def hash_value(value):
    require(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None,
            "Missing or invalid reviewed receipt hash")
    return value


def positive(value):
    require(type(value) is int and value > 0, "Invalid reviewed identifier")
    return value


def event(action, **fields):
    print(json.dumps(dict(action=action, **fields), sort_keys=True), flush=True)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("API redirect refused")


class Github:
    def __init__(self, delete_paths):
        self.delete_paths = frozenset(delete_paths)
        self.opener = urllib.request.build_opener(NoRedirect())
        self.token = os.environ.get("GITHUB_TOKEN", "")
        require(bool(self.token), "Workflow authentication is unavailable")

    def call(self, path, method="GET", absent=False):
        require(path.startswith(PREFIX + "/") and ".." not in path and "#" not in path,
                "Request escaped the expected repository")
        require(method == "GET" or method == "DELETE" and path in self.delete_paths,
                "Only exact allowlisted release deletions are supported")
        req = urllib.request.Request(API + path, method=method, headers={
            "Authorization": "Bearer " + self.token,
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "PuertoBravo-reviewed-release-cleanup",
        })
        try:
            with self.opener.open(req, timeout=60) as response:
                if method == "DELETE":
                    require(response.status == 204, "Deletion did not return 204")
                    return None
                raw = response.read(16 * 1024 * 1024 + 1)
                require(len(raw) <= 16 * 1024 * 1024, "API response exceeds the audit limit")
                return json.loads(raw)
        except urllib.error.HTTPError as error:
            if method == "GET" and absent and error.code == 404:
                return None
            raise RuntimeError("GitHub API returned " + str(error.code) + " for " + method + " " + path) from None

    def pages(self, path):
        result = []
        for page in range(1, 101):
            rows = self.call(path + ("&" if "?" in path else "?") + "per_page=100&page=" + str(page))
            require(isinstance(rows, list), "Unexpected paginated API response")
            result.extend(rows)
            if len(rows) < 100:
                return result
        raise ValueError("API pagination exceeded the audit limit")

    def release(self, ident):
        data = self.call(PREFIX + "/releases/" + str(ident))
        data["assets"] = self.pages(PREFIX + "/releases/" + str(ident) + "/assets")
        return data


def asset_record(asset):
    return {key: asset.get(key) for key in FIELDS}


def assets_by_id(release):
    assets = release.get("assets", [])
    require(isinstance(assets, list), "Release assets are not a list")
    result = {positive(asset["id"]): asset_record(asset) for asset in assets}
    require(len(result) == len(assets), "Duplicate release asset identifiers")
    require(len({asset["name"] for asset in assets}) == len(assets), "Duplicate release asset names")
    return result


def check_release(actual, expected):
    require(all(actual.get(key) == expected.get(key) for key in RELEASE_FIELDS),
            "Release identity changed: " + expected["tag_name"])
    require(assets_by_id(actual) == assets_by_id(expected),
            "Release asset inventory changed: " + expected["tag_name"])


def public_json(asset, limit):
    url = asset["browser_download_url"]
    parsed = urllib.parse.urlsplit(url)
    require(parsed.scheme == "https" and parsed.hostname == "github.com"
            and parsed.path.startswith("/" + REPO + "/releases/download/"), "Unexpected JSON asset URL")
    require(0 < asset["size"] <= limit, "Unexpected JSON asset size")
    req = urllib.request.Request(url, headers={"User-Agent": "PuertoBravo-reviewed-release-cleanup"})
    with urllib.request.urlopen(req, timeout=60) as response:
        final = urllib.parse.urlsplit(response.url)
        require(final.scheme == "https" and final.hostname in HOSTS, "Unexpected public JSON redirect")
        raw = response.read(limit + 1)
    require(len(raw) == asset["size"] and len(raw) <= limit, "JSON asset size changed")
    require("sha256:" + sha(raw) == asset["digest"], "JSON asset hash changed")
    return json.loads(raw), sha(raw)


def links(value):
    if isinstance(value, dict):
        return set().union(set(), *(links(v) for v in value.values()))
    if isinstance(value, list):
        return set().union(set(), *(links(v) for v in value))
    return {value} if isinstance(value, str) and value.startswith(("https://", "http://")) else set()


def refs(api):
    rows = api.call(PREFIX + "/git/matching-refs/")
    require(isinstance(rows, list) and rows, "Unable to snapshot all Git refs")
    result = {row["ref"]: (row["object"]["type"], row["object"]["sha"]) for row in rows}
    require(len(result) == len(rows), "Duplicate Git refs")
    return result


def tag_commit(api, tag):
    obj = api.call(PREFIX + "/git/ref/tags/" + urllib.parse.quote(tag, safe=""))["object"]
    for unused in range(8):
        if obj["type"] == "commit":
            return obj["sha"]
        require(obj["type"] == "tag", "Unexpected tag object")
        obj = api.call(PREFIX + "/git/tags/" + obj["sha"])["object"]
    raise ValueError("Tag nesting exceeds the audit limit")


def validate_config(cfg):
    require(cfg.get("schema") == 1 and cfg.get("repository") == REPO, "Wrong cleanup repository or schema")
    require(cfg.get("trigger_branch") == "work/release-cleanup-20261212", "Wrong cleanup branch")
    require(re.fullmatch(r"[0-9a-f]{40}", str(cfg.get("candidate_source", ""))) is not None, "Invalid candidate source")
    positive(cfg["publication_run"])
    latest = cfg["latest"]
    require(latest["tag"] == "cheats-v1.8.5.6" and latest["version"] == "1.8.5.6"
            and latest["base_version"] == "1.8.5" and latest["previous_version"] == "1.8.5.5",
            "Unexpected retained release")
    positive(latest["release_id"])
    hash_value(latest["receipt_sha256"])
    require({r["tag_name"] for r in cfg["delete_releases"]} == OLD_TAGS, "Historical release scope changed")
    retained = {r["tag_name"]: r for r in cfg["retained_releases"]}
    require(set(retained) == {"cheats-stable", "cheats-v1.8.5.4"}, "Protected release scope changed")
    ids = [positive(r["id"]) for r in cfg["delete_releases"] + cfg["retained_releases"]] + [latest["release_id"]]
    require(len(ids) == len(set(ids)), "Conflicting release identifiers")
    for row in cfg["delete_releases"] + cfg["retained_releases"]:
        require(row["draft"] is False and row["prerelease"] is False, "Only inventoried published releases are allowed")
        for asset in row["assets"]:
            positive(asset["id"])
            require(asset["state"] == "uploaded" and asset["size"] > 0, "Invalid inventoried asset")
            hash_value(asset["digest"].removeprefix("sha256:"))
            expected_url = "https://github.com/" + REPO + "/releases/download/" + row["tag_name"] + "/" + asset["name"]
            require(asset["browser_download_url"] == expected_url, "Inventoried asset URL changed")
    for tag, row in retained.items():
        deleting = set(row["delete_asset_ids"])
        keep = {a["name"] for a in row["assets"] if a["id"] not in deleting}
        require(deleting <= set(assets_by_id(row)), "Unknown asset deletion")
        require(keep == (STABLE_NAMES if tag == "cheats-stable" else {CORE4}), "A live asset would be deleted")
        if tag == "cheats-stable":
            for asset in row["assets"]:
                if asset["id"] in deleting:
                    require(re.fullmatch(r"(componentes-backup-[0-9a-f]{16}|version-backup-1\.8\.5\.[123]-[0-9a-f]{16})\.json", asset["name"]) is not None,
                            "Nonhistorical stable asset selected")
    require(set(cfg["manifest_hashes"]) == {"version.json", "componentes.json", "comunidad.json"},
            "Live manifest set changed")


def completed_publication(api, cfg):
    run = api.call(PREFIX + "/actions/runs/" + str(cfg["publication_run"]))
    require(run.get("status") == "completed" and run.get("conclusion") == "success"
            and run.get("head_sha") == cfg["candidate_source"]
            and run.get("head_branch") == cfg["publication_branch"]
            and run.get("path") == cfg["publication_workflow"]
            and run.get("event") == "push", "Exact candidate publication has not completed successfully")
    jobs = api.call(PREFIX + "/actions/runs/" + str(cfg["publication_run"]) + "/jobs?per_page=100")["jobs"]
    publication = [j for j in jobs if j.get("name") == cfg["publication_job"]]
    require(len(publication) == 1 and publication[0].get("status") == "completed"
            and publication[0].get("conclusion") == "success", "Publisher byte-verification job did not pass")
    return run


def latest_release(api, cfg, read_receipt=True):
    run = completed_publication(api, cfg)
    expected = cfg["latest"]
    release = api.release(expected["release_id"])
    listed = api.call(PREFIX + "/releases/latest")
    require(listed.get("id") == release["id"] and release["tag_name"] == expected["tag"]
            and release["draft"] is False and release["prerelease"] is False
            and release["target_commitish"] == cfg["candidate_source"]
            and tag_commit(api, expected["tag"]) == cfg["candidate_source"], "Verified .6 is not the published Latest release")
    asset_map = {asset["name"]: asset for asset in release["assets"]}
    names = {"release-receipt.json"} | {"PuertoBravo-" + expected["tag"] + "-" + kind + ".zip"
                                      for kind in ("windows-x64", "portable", "source")}
    require(set(asset_map) == names, "Latest package set changed")
    receipt_asset = asset_map["release-receipt.json"]
    require(receipt_asset["digest"] == "sha256:" + expected["receipt_sha256"], "Latest receipt identity changed")
    if not read_receipt:
        return release
    report, digest = public_json(receipt_asset, 32 * 1024 * 1024)
    require(digest == expected["receipt_sha256"], "Latest receipt bytes differ from review")
    edition = {"formato": 1, "edicion": "bashue1984-puertobravo-cheats", "repositorio": REPO,
               "canal": "cheats-stable", "version": expected["version"], "version_base": expected["base_version"]}
    require(report.get("schema") == 1 and report.get("published") is False and report.get("signed") is False
            and report.get("edition") == edition and report.get("tag") == expected["tag"]
            and report.get("source_sha") == cfg["candidate_source"]
            and str(report.get("run_id")) == str(cfg["publication_run"])
            and str(report.get("run_attempt", "")).isdigit()
            and 0 < int(report["run_attempt"]) <= run["run_attempt"]
            and report.get("previous_version") == expected["previous_version"], "Latest receipt provenance differs")
    hash_value(report["candidate_sha256"])
    require(set(report.get("assets", {})) == {"windows-x64", "portable", "source"}, "Receipt package set changed")
    for kind, package in report["assets"].items():
        name = "PuertoBravo-" + expected["tag"] + "-" + kind + ".zip"
        actual = asset_map[name]
        require(package["file"] == name and actual["state"] == "uploaded"
                and actual["size"] == package["bytes"]
                and actual["digest"] == "sha256:" + hash_value(package["sha256"]), "Latest package differs from trusted receipt")
    marker = "<!-- puertobravo-manual-release " + cfg["candidate_source"] + " " + digest + " -->"
    require(marker in release.get("body", ""), "Latest release provenance marker differs")
    return release


def main(configuration, apply=False):
    cfg = json.loads(json.dumps(configuration))
    validate_config(cfg)
    require(os.environ.get("GITHUB_REPOSITORY") == REPO and os.environ.get("GITHUB_EVENT_NAME") == "push"
            and os.environ.get("GITHUB_REF") == "refs/heads/" + cfg["trigger_branch"], "Wrong execution context")
    operations = [("release", row["id"], PREFIX + "/releases/" + str(row["id"])) for row in cfg["delete_releases"]]
    operations += [("asset", ident, PREFIX + "/releases/assets/" + str(ident))
                   for row in cfg["retained_releases"] for ident in row["delete_asset_ids"]]
    api = Github(path for kind, ident, path in operations)
    before_refs = refs(api)
    expected = {row["id"]: row for row in cfg["delete_releases"] + cfg["retained_releases"]}
    latest = latest_release(api, cfg)
    expected[latest["id"]] = latest
    stable = next(row for row in cfg["retained_releases"] if row["tag_name"] == "cheats-stable")
    live_assets = {asset["name"]: asset for asset in stable["assets"]}
    referenced = set()
    for name, digest in cfg["manifest_hashes"].items():
        data, actual = public_json(live_assets[name], 64 * 1024)
        require(actual == digest, "Live manifest differs from the reviewed audit")
        referenced |= links(data)
    require(referenced == set(cfg["live_dependencies"]), "Live manifest dependencies changed")
    protected_urls = {a["browser_download_url"] for row in cfg["retained_releases"]
                      for a in row["assets"] if a["id"] not in row["delete_asset_ids"]}
    require(referenced | {cfg["candidate_seed"]} <= protected_urls, "A required dependency is not protected")

    def guard():
        require(refs(api) == before_refs, "Git refs changed during cleanup; stop for review")
        rows = api.pages(PREFIX + "/releases")
        require({row["id"] for row in rows} == set(expected), "Release list changed; stop for review")
        latest_now = latest_release(api, cfg, read_receipt=False)
        check_release(latest_now, latest)
        for ident, planned in expected.items():
            check_release(api.release(ident), planned)

    guard()
    event("reviewed-plan", apply=apply, deletes=len(operations), source=cfg["candidate_source"],
          receipt_sha256=cfg["latest"]["receipt_sha256"])
    if not apply:
        return
    for kind, ident, path in operations:
        guard()
        if kind == "asset":
            parent = next(row for row in expected.values() if ident in assets_by_id(row))
            require(parent["tag_name"] in {"cheats-stable", "cheats-v1.8.5.4"}, "Asset deletion escaped retained release")
            actual = api.call(path)
            require(asset_record(actual) == assets_by_id(parent)[ident], "Asset changed immediately before deletion")
        else:
            require(expected[ident]["tag_name"] in OLD_TAGS, "Release deletion escaped historical allowlist")
            check_release(api.release(ident), expected[ident])
        event("deleting-" + kind, id=ident)
        api.call(path, method="DELETE")
        require(api.call(path, absent=True) is None, "Deleted item is still present")
        if kind == "release":
            del expected[ident]
        else:
            parent["assets"] = [asset for asset in parent["assets"] if asset["id"] != ident]
        event("verified-deleted-" + kind, id=ident)
    guard()
    event("cleanup-complete", source=cfg["candidate_source"], preserved_release_ids=sorted(expected),
          git_refs_unchanged=True, live_manifests_unchanged=True)


if __name__ == "__main__":
    raise SystemExit("Use the reviewed cleanup-branch workflow. This module never applies changes by itself.")
