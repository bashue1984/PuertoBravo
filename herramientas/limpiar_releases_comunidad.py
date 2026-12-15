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
REPOSITORY_ID = 1473257834
MAX_PROVENANCE_JOBS = 100
CANDIDATE_JOBS = ("Architecture and lint", "Unit tests and negative controls", "Focused gameplay checks",
                  "Focused updater checks", "Annual calendar (0.1)", "Annual calendar (1)", "Annual calendar (12)",
                  "Compile and verify a candidate artifact", "Prepare verified manual release packages")
PUBLICATION_JOB = "Publish verified manual community release"
OLD_TAGS = {"cheats-v1.8.7.1"}
OLD_RELEASE_ID = 482915822
OLD_VERSION_ASSET = 884275192
OLD_VERSION_HASH = "b98b8e707d858c969d2b4d5bd5bdee13398c214bf863cc8400d71875933d32a7"
OLD_BACKUP = "version-backup-1.8.7.1-" + OLD_VERSION_HASH[:16] + ".json"
STABLE_NAMES = {"PuertoBravo-The-Testament-of-Truth-2.zip", "version.json", "componentes.json", "comunidad.json",
                "phonon-model-q8-f5b769a942dab2a3.zip",
                "PuertoBravo-cheats-v1.8.5.1-musica.zip", "PuertoBravo-cheats-v1.8.5.1-radio.zip"}
MUSIC = "PuertoBravo-cheats-v1.8.5.1-musica.zip"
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


def receipt_identifier(value):
    require(type(value) is int or isinstance(value, str) and re.fullmatch(r"[1-9][0-9]*", value) is not None,
            "Invalid receipt identifier")
    return positive(int(value))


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
        require((path == PREFIX or path.startswith(PREFIX + "/")) and ".." not in path and "#" not in path,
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
    require(cfg.get("schema") == 2 and cfg.get("ready") is True and cfg.get("repository") == REPO, "Wrong cleanup repository or schema")
    require(cfg.get("trigger_branch") == "release/cleanup-1.8.7.2", "Wrong cleanup branch")
    require(re.fullmatch(r"[0-9a-f]{40}", str(cfg.get("candidate_source", ""))) is not None, "Invalid candidate source")
    positive(cfg["publication_run"])
    candidate_attempt = positive(cfg["candidate_attempt"])
    publication_attempt = positive(cfg["publication_attempt"])
    require(publication_attempt >= candidate_attempt, "Publication precedes the candidate attempt")
    require(cfg.get("publication_job") == PUBLICATION_JOB, "Unexpected publisher verification job")
    default_ref = cfg.get("default_branch_ref", "")
    require(isinstance(default_ref, str) and re.fullmatch(r"refs/heads/[A-Za-z0-9._/-]+", default_ref) is not None
            and all(part not in ("", ".", "..") for part in default_ref.split("/")),
            "Missing reviewed default branch ref")
    require(re.fullmatch(r"[0-9a-f]{40}", str(cfg.get("default_merge_commit", ""))) is not None,
            "Missing reviewed default merge commit")
    latest = cfg["latest"]
    require(latest["tag"] == "cheats-v1.8.7.2" and latest["version"] == "1.8.7.2"
            and latest["base_version"] == "1.8.7" and latest["previous_version"] == "1.8.7.1",
            "Unexpected retained release")
    positive(latest["release_id"])
    hash_value(latest["receipt_sha256"])
    activation = cfg["activation"]
    positive(activation["run_id"])
    positive(activation["attempt"])
    require(re.fullmatch(r"[0-9a-f]{40}", str(activation.get("source_sha", ""))) is not None,
            "Missing reviewed activation source")
    require(all(isinstance(activation.get(key), str) and activation[key]
                for key in ("branch", "workflow", "job")), "Missing activation workflow identity")
    hash_value(activation["receipt_sha256"])
    for key, name in (("version_asset", "version.json"), ("activation_asset", "activation-receipt.json")):
        asset = latest.get(key)
        require(isinstance(asset, dict), "Missing reviewed latest asset: " + name)
        positive(asset["id"])
        require(asset["name"] == name and asset["state"] == "uploaded" and asset["size"] > 0,
                "Invalid reviewed latest asset")
        hash_value(asset["digest"].removeprefix("sha256:"))
        require(asset["browser_download_url"] == "https://github.com/" + REPO + "/releases/download/" + latest["tag"] + "/" + name,
                "Unexpected reviewed latest asset URL")
    require(latest["activation_asset"]["digest"] == "sha256:" + activation["receipt_sha256"],
            "Reviewed activation receipt identity differs")
    require({r["tag_name"] for r in cfg["delete_releases"]} == OLD_TAGS, "Historical release scope changed")
    require(len(cfg["delete_releases"]) == 1 and cfg["delete_releases"][0]["id"] == OLD_RELEASE_ID,
            "Only the reviewed predecessor release may be removed")
    retained = {r["tag_name"]: r for r in cfg["retained_releases"]}
    require(set(retained) == {"cheats-stable"}, "Protected release scope changed")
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
        require(keep == STABLE_NAMES, "A live asset would be deleted")
        if tag == "cheats-stable":
            require(deleting == {OLD_VERSION_ASSET}, "Only the predecessor version backup may be removed")
            backup = assets_by_id(row).get(OLD_VERSION_ASSET, {})
            require(backup.get("name") == OLD_BACKUP and backup.get("size") == 10661
                    and backup.get("digest") == "sha256:" + OLD_VERSION_HASH,
                    "The predecessor version backup differs from its reviewed identity")
    require(set(cfg["manifest_hashes"]) == {"version.json", "componentes.json", "comunidad.json"},
            "Live manifest set changed")
    for digest in cfg["manifest_hashes"].values():
        hash_value(digest)
    require(latest["version_asset"]["digest"] == "sha256:" + cfg["manifest_hashes"]["version.json"],
            "Versioned and stable core manifests must match")
    stable = retained["cheats-stable"]
    require(cfg.get("remove_ambient_music") is False, "The reviewed operation must retain ambient music")
    music, component = cfg["protected_music"], cfg["protected_component"]
    require(music["id"] == 865784629 and music["name"] == MUSIC
            and assets_by_id(stable).get(music["id"]) == music
            and music["id"] not in stable["delete_asset_ids"], "Active ambient music is not protected")
    require(component["id"] == 865786680 and component["name"] == "componentes.json"
            and component["digest"] == "sha256:aa3ccfeb639412c308859ac15e3843e8e31f02870852583d2f4ba64701d2eb05"
            and component["size"] == 1821 and assets_by_id(stable).get(component["id"]) == component
            and component["id"] not in stable["delete_asset_ids"]
            and cfg["manifest_hashes"]["componentes.json"] == component["digest"].removeprefix("sha256:"),
            "The signed music component catalog changed")
    require(cfg["remaining_component_ids"] == ["community-music-musica", "community-music-radio"],
            "Both music components must remain available")
    require(isinstance(cfg["external_dependencies"], list), "Missing reviewed external dependencies")


def completed_attempt(api, ident, attempt, source, branch, workflow, required, successful=True):
    """Comprueba el intento revisado completo, sin seguir el alias del último intento."""
    positive(ident)
    positive(attempt)
    path = PREFIX + "/actions/runs/" + str(ident) + "/attempts/" + str(attempt)
    run = api.call(path)
    require(isinstance(run, dict), "The exact Actions attempt is not an object")
    require(run.get("id") == ident and run.get("run_attempt") == attempt
            and run.get("status") == "completed"
            and (not successful or run.get("conclusion") == "success")
            and run.get("head_sha") == source and run.get("head_branch") == branch
            and run.get("path") == workflow and run.get("event") == "push"
            and run.get("repository", {}).get("id") == REPOSITORY_ID
            and run.get("repository", {}).get("full_name") == REPO,
            "Exact reviewed Actions attempt provenance differs")
    listing = api.call(path + "/jobs?per_page=" + str(MAX_PROVENANCE_JOBS))
    require(isinstance(listing, dict), "The exact attempt job listing is not an object")
    total, jobs = listing.get("total_count"), listing.get("jobs")
    require(type(total) is int and 1 <= total <= MAX_PROVENANCE_JOBS
            and isinstance(jobs, list) and len(jobs) == total, "Incomplete or oversized attempt job listing")
    names, identities = {}, set()
    for job in jobs:
        require(isinstance(job, dict) and isinstance(job.get("name"), str) and bool(job["name"])
                and job.get("run_id") == ident and job.get("run_attempt") == attempt
                and job.get("head_sha") == source, "Job escaped the exact reviewed Actions attempt")
        job_id = positive(job.get("id"))
        require(job["name"] not in names and job_id not in identities, "Duplicate attempt job name or identity")
        names[job["name"]] = job
        identities.add(job_id)
    for name in required:
        job = names.get(name, {})
        require(job.get("status") == "completed" and job.get("conclusion") == "success",
                "A required exact-attempt job has not passed")
    return run


def completed_publication(api, cfg):
    candidate, publication = cfg["candidate_attempt"], cfg["publication_attempt"]
    ident, source = cfg["publication_run"], cfg["candidate_source"]
    branch, workflow = cfg["publication_branch"], cfg["publication_workflow"]
    if candidate == publication:
        return completed_attempt(api, ident, candidate, source, branch, workflow,
                                 (*CANDIDATE_JOBS, PUBLICATION_JOB))
    completed_attempt(api, ident, candidate, source, branch, workflow, CANDIDATE_JOBS, successful=False)
    return completed_attempt(api, ident, publication, source, branch, workflow, (PUBLICATION_JOB,))


def default_merge(api, cfg):
    """Exige el merge revisado de dos padres, con el árbol exacto del candidato."""
    repository = api.call(PREFIX)
    expected_ref = cfg["default_branch_ref"]
    require(repository.get("id") == REPOSITORY_ID and repository.get("full_name") == REPO
            and "refs/heads/" + str(repository.get("default_branch")) == expected_ref,
            "Repository default branch differs from review")
    route = PREFIX + "/git/ref/" + urllib.parse.quote(expected_ref.removeprefix("refs/"), safe="/")
    current = api.call(route)
    require(current.get("ref") == expected_ref and current.get("object", {}).get("type") == "commit"
            and current["object"].get("sha") == cfg["default_merge_commit"],
            "Default branch has not reached the reviewed merge")
    merged = api.call(PREFIX + "/git/commits/" + cfg["default_merge_commit"])
    source = api.call(PREFIX + "/git/commits/" + cfg["candidate_source"])
    parents = merged.get("parents", [])
    require(merged.get("sha") == cfg["default_merge_commit"] and source.get("sha") == cfg["candidate_source"]
            and isinstance(parents, list) and len(parents) == 2
            and isinstance(parents[0], dict) and isinstance(parents[1], dict)
            and re.fullmatch(r"[0-9a-f]{40}", str(parents[0].get("sha", ""))) is not None
            and parents[0]["sha"] != cfg["candidate_source"]
            and parents[1].get("sha") == cfg["candidate_source"],
            "Reviewed default merge does not directly retain the candidate and previous default history")
    source_tree = source.get("tree", {}).get("sha", "")
    require(re.fullmatch(r"[0-9a-f]{40}", str(source_tree)) is not None
            and merged.get("tree", {}).get("sha") == source_tree,
            "Default merge tree differs from the exact candidate source")

def latest_release(api, cfg, read_receipt=True):
    completed_publication(api, cfg)
    expected = cfg["latest"]
    release = api.release(expected["release_id"])
    listed = api.call(PREFIX + "/releases/latest")
    require(listed.get("id") == release["id"] and release["tag_name"] == expected["tag"]
            and release["draft"] is False and release["prerelease"] is False
            and release["target_commitish"] == cfg["candidate_source"]
            and tag_commit(api, expected["tag"]) == cfg["candidate_source"], "Verified .6 is not the published Latest release")
    asset_map = {asset["name"]: asset for asset in release["assets"]}
    names = {"release-receipt.json", "version.json", "activation-receipt.json"} | {"PuertoBravo-" + expected["tag"] + "-" + kind + ".zip"
                                      for kind in ("windows-x64", "portable", "source")}
    require(set(asset_map) == names, "Latest package set changed")
    for key in ("version_asset", "activation_asset"):
        require(asset_record(asset_map[expected[key]["name"]]) == expected[key], "Latest signed activation asset changed")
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
            and receipt_identifier(report.get("run_attempt")) == cfg["candidate_attempt"]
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


def completed_activation(api, cfg):
    activation = cfg["activation"]
    return completed_attempt(api, activation["run_id"], activation["attempt"], activation["source_sha"],
                             activation["branch"], activation["workflow"], (activation["job"],))

def activation_receipt(api, cfg, latest, stable):
    run = completed_activation(api, cfg)
    receipt = cfg["latest"]["activation_asset"]
    report, digest = public_json(receipt, 256 * 1024)
    expected = cfg["activation"]
    require(digest == expected["receipt_sha256"], "Activation receipt bytes differ from review")
    require(report.get("schema") == 1 and report.get("version") == cfg["latest"]["version"]
            and report.get("source_sha") == cfg["candidate_source"]
            and report.get("receipt_sha256") == cfg["latest"]["receipt_sha256"]
            and receipt_identifier(report.get("release_id")) == latest["id"]
            and str(report.get("manual_run")) == str(cfg["publication_run"])
            and str(report.get("activation_run")) == str(expected["run_id"])
            and report.get("activation_source_sha") == expected["source_sha"]
            and report.get("automatic_updates") is True and report.get("music_entry_removed") is False
            and report.get("ambient_music_zip_retained") is True and report.get("local_music_modified") is False
            and report.get("signatures_verified") == {"core": True, "components": True},
            "Activation receipt provenance or signed-feed verification differs")
    for key in ("candidate_attempt", "publication_attempt", "activation_attempt"):
        require(str(report.get(key, "")).isdigit() and int(report[key]) > 0, "Invalid activation receipt attempt")
    require(int(report["activation_attempt"]) == cfg["activation"]["attempt"] == run["run_attempt"]
            and int(report["candidate_attempt"]) == cfg["candidate_attempt"]
            and int(report["publication_attempt"]) == cfg["publication_attempt"],
            "Activation receipt attempts differ from the exact reviewed pins")
    completed_publication(api, cfg)
    by_id, by_name = assets_by_id(stable), {a["name"]: a for a in stable["assets"]}
    for key, name in (("core_manifest", "version.json"), ("component_manifest", "componentes.json")):
        item, asset = report[key], by_name[name]
        require(item["stable_asset_id"] == asset["id"] and item["bytes"] == asset["size"]
                and item["sha256"] == cfg["manifest_hashes"][name]
                and asset["digest"] == "sha256:" + item["sha256"], "Activation live manifest differs")
        if key == "core_manifest":
            backup = by_id.get(item["backup_asset_id"])
            require(backup is not None and backup["name"] == item["backup_name"]
                    and backup["digest"] == "sha256:" + hash_value(item["previous_sha256"])
                    and backup["id"] in stable["delete_asset_ids"], "Activation backup differs from reviewed inventory")
        else:
            require(item["backup_asset_id"] is None and item["backup_name"] is None
                    and item["previous_sha256"] == item["sha256"],
                    "Core-only activation must leave the component catalog unchanged")
    require(report["core_manifest"]["versioned_asset_id"] == cfg["latest"]["version_asset"]["id"],
            "Activation versioned core manifest differs")
    require(report["component_manifest"]["remaining_component_ids"] == cfg["remaining_component_ids"],
            "Activation left an unexpected component")
    names = {"library": "PuertoBravo-The-Testament-of-Truth-2.zip", "music": MUSIC, "radio": "PuertoBravo-cheats-v1.8.5.1-radio.zip",
             "model": "phonon-model-q8-f5b769a942dab2a3.zip", "comunidad": "comunidad.json"}
    require(set(report["preserved_assets"]) == set(names), "Activation preserved asset set differs")
    for key, name in names.items():
        require(report["preserved_assets"][key] == asset_record(by_name[name]),
                "Activation preserved asset identity differs")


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
    default_merge(api, cfg)
    expected = {row["id"]: row for row in cfg["delete_releases"] + cfg["retained_releases"]}
    latest = latest_release(api, cfg)
    expected[latest["id"]] = latest
    stable = next(row for row in cfg["retained_releases"] if row["tag_name"] == "cheats-stable")
    activation_receipt(api, cfg, latest, stable)
    live_assets = {asset["name"]: asset for asset in stable["assets"]}
    referenced, manifests = set(), {}
    for name, digest in cfg["manifest_hashes"].items():
        data, actual = public_json(live_assets[name], 64 * 1024)
        require(actual == digest, "Live manifest differs from the reviewed audit")
        referenced |= links(data)
        manifests[name] = data
    require(referenced == set(cfg["live_dependencies"]), "Live manifest dependencies changed")
    require(all(isinstance(manifests[name].get("firma_ed25519"), str) and manifests[name]["firma_ed25519"]
                for name in ("version.json", "componentes.json")), "A live activated manifest is unsigned")
    core_url = "https://github.com/" + REPO + "/releases/download/" + cfg["latest"]["tag"] + "/PuertoBravo-" + cfg["latest"]["tag"] + "-windows-x64.zip"
    require(manifests["version.json"].get("version") == cfg["latest"]["version"]
            and core_url in links(manifests["version.json"]), "Live core feed has not moved to verified .7")
    require(cfg["protected_music"]["browser_download_url"] in links(manifests["componentes.json"]),
            "The active ambient music component disappeared")
    require(sorted(item["id"] for item in manifests["componentes.json"]["componentes"]) == cfg["remaining_component_ids"],
            "Live component catalog no longer contains both reviewed music entries")
    protected_urls = {a["browser_download_url"] for row in cfg["retained_releases"]
                      for a in row["assets"] if a["id"] not in row["delete_asset_ids"]}
    protected_urls |= {a["browser_download_url"] for a in latest["assets"]}
    external = {url for url in referenced if not url.startswith("https://github.com/" + REPO + "/releases/download/")}
    require(external == set(cfg["external_dependencies"]), "External manifest dependencies differ from review")
    require((referenced - external) | {cfg["candidate_seed"]} <= protected_urls,
            "A required dependency is not protected")

    def guard():
        require(refs(api) == before_refs, "Git refs changed during cleanup; stop for review")
        default_merge(api, cfg)
        rows = api.pages(PREFIX + "/releases")
        require({row["id"] for row in rows} == set(expected), "Release list changed; stop for review")
        completed_activation(api, cfg)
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
            require(parent["tag_name"] == "cheats-stable", "Asset deletion escaped retained release")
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
