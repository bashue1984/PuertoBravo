"""Pruebas de limpieza con API y manifiestos simulados; ninguna red autenticada."""
import copy
import io
import json
import os
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

import cleanup_module as C


class Fixture:
    def __init__(self):
        self.cfg = copy.deepcopy(C.REVIEWED_CONFIG)
        self.cfg["latest"]["release_id"] = 990000001
        self.cfg["latest"]["receipt_sha256"] = "a" * 64
        self.deleted = []
        self.allowed = set()
        self.refs_reads = 0
        self.before_second_refs = None
        self.after_delete = None
        self.feed_hash_override = None
        self.releases = {r["id"]: copy.deepcopy(r)
                         for r in self.cfg["delete_releases"] + self.cfg["retained_releases"]}
        self.latest_id = self.cfg["latest"]["release_id"]
        self.references = {"refs/heads/example": ("commit", "b" * 40)}
        for release in self.releases.values():
            self.references["refs/tags/" + release["tag_name"]] = ("commit", release["target_commitish"])
        self.references["refs/tags/cheats-v1.8.5.6"] = ("commit", self.cfg["candidate_source"])
        self.run = {"status": "completed", "conclusion": "success",
                    "head_sha": self.cfg["candidate_source"], "head_branch": self.cfg["publication_branch"],
                    "path": self.cfg["publication_workflow"], "event": "push", "run_attempt": 1}
        self.job = {"name": self.cfg["publication_job"], "status": "completed", "conclusion": "success"}
        self.report = {
            "schema": 1, "published": False, "signed": False, "tag": "cheats-v1.8.5.6",
            "edition": {"formato": 1, "edicion": "bashue1984-puertobravo-cheats",
                        "repositorio": C.REPO, "canal": "cheats-stable",
                        "version": "1.8.5.6", "version_base": "1.8.5"},
            "source_sha": self.cfg["candidate_source"], "run_id": str(self.cfg["publication_run"]),
            "run_attempt": "1", "previous_version": "1.8.5.5", "candidate_sha256": "c" * 64,
            "assets": {},
        }
        packages = []
        for index, kind in enumerate(("windows-x64", "portable", "source")):
            name = "PuertoBravo-cheats-v1.8.5.6-" + kind + ".zip"
            digest = str(index + 1) * 64
            self.report["assets"][kind] = {"file": name, "bytes": 100 + index, "sha256": digest}
            packages.append({"id": 990000010 + index, "name": name, "size": 100 + index,
                             "digest": "sha256:" + digest, "state": "uploaded",
                             "browser_download_url": self.url("cheats-v1.8.5.6", name)})
        self.releases[self.latest_id] = {
            "id": self.latest_id, "tag_name": "cheats-v1.8.5.6",
            "target_commitish": self.cfg["candidate_source"], "draft": False, "prerelease": False,
            "assets": packages, "body": "",
        }
        self.refresh_receipt()
        self.manifests = {
            "version.json": {"version": "1.8.5.4", "url": self.cfg["live_dependencies"][0]},
            "componentes.json": {"componentes": [{"url": url} for url in self.cfg["live_dependencies"][1:]]},
            "comunidad.json": {},
        }

    @staticmethod
    def url(tag, name):
        return "https://github.com/" + C.REPO + "/releases/download/" + tag + "/" + name

    def refresh_receipt(self):
        raw = json.dumps(self.report, sort_keys=True).encode()
        digest = C.sha(raw)
        self.cfg["latest"]["receipt_sha256"] = digest
        latest = self.releases[self.latest_id]
        latest["assets"] = [a for a in latest["assets"] if a["name"] != "release-receipt.json"]
        latest["assets"].append({"id": 990000020, "name": "release-receipt.json",
                                 "size": len(raw), "digest": "sha256:" + digest, "state": "uploaded",
                                 "browser_download_url": self.url("cheats-v1.8.5.6", "release-receipt.json")})
        latest["body"] = "<!-- puertobravo-manual-release " + self.cfg["candidate_source"] + " " + digest + " -->"

    def constructor(self, allowed):
        self.allowed = set(allowed)
        return self

    def release(self, ident):
        return copy.deepcopy(self.releases[ident])

    def pages(self, path):
        if path == C.PREFIX + "/releases":
            return copy.deepcopy(list(self.releases.values()))
        raise AssertionError("Unexpected fake pagination path: " + path)

    def call(self, path, method="GET", absent=False):
        if method == "DELETE":
            if path not in self.allowed:
                raise AssertionError("Unlisted fake deletion")
            if "/releases/assets/" in path:
                ident = int(path.rsplit("/", 1)[1])
                parent = next(r for r in self.releases.values() if any(a["id"] == ident for a in r["assets"]))
                parent["assets"] = [a for a in parent["assets"] if a["id"] != ident]
            else:
                del self.releases[int(path.rsplit("/", 1)[1])]
            self.deleted.append(path)
            if self.after_delete:
                self.after_delete()
            return None
        if path == C.PREFIX + "/git/matching-refs/":
            self.refs_reads += 1
            if self.refs_reads == 2 and self.before_second_refs:
                self.before_second_refs()
            return [{"ref": ref, "object": {"type": kind, "sha": sha}}
                    for ref, (kind, sha) in self.references.items()]
        if path.startswith(C.PREFIX + "/git/ref/tags/"):
            tag = path.split("/git/ref/tags/", 1)[1]
            kind, sha = self.references["refs/tags/" + tag]
            return {"object": {"type": kind, "sha": sha}}
        if path == C.PREFIX + "/actions/runs/" + str(self.cfg["publication_run"]):
            return copy.deepcopy(self.run)
        if path == C.PREFIX + "/actions/runs/" + str(self.cfg["publication_run"]) + "/jobs?per_page=100":
            return {"jobs": [copy.deepcopy(self.job)]}
        if path == C.PREFIX + "/releases/latest":
            return self.release(self.latest_id)
        if "/releases/assets/" in path:
            ident = int(path.rsplit("/", 1)[1])
            for release in self.releases.values():
                for asset in release["assets"]:
                    if asset["id"] == ident:
                        return copy.deepcopy(asset)
            if absent:
                return None
        elif path.startswith(C.PREFIX + "/releases/"):
            ident = int(path.rsplit("/", 1)[1])
            if ident in self.releases:
                return self.release(ident)
            if absent:
                return None
        raise AssertionError("Unexpected fake request: " + method + " " + path)

    def public_json(self, asset, limit):
        if asset["name"] == "release-receipt.json":
            return copy.deepcopy(self.report), self.cfg["latest"]["receipt_sha256"]
        digest = self.feed_hash_override or self.cfg["manifest_hashes"][asset["name"]]
        return copy.deepcopy(self.manifests[asset["name"]]), digest

    def invoke(self, apply=True):
        with patch.object(C, "Github", side_effect=self.constructor), \
                patch.object(C, "public_json", side_effect=self.public_json), redirect_stdout(io.StringIO()):
            C.main(self.cfg, apply=apply)


class Response:
    status = 204

    def __init__(self, raw=b"", url="https://release-assets.githubusercontent.com/example"):
        self.raw, self.url = raw, url

    def __enter__(self):
        return self

    def __exit__(self, *unused):
        return False

    def read(self, limit):
        return self.raw[:limit]


class TestCleanup(unittest.TestCase):
    def setUp(self):
        self.environment = patch.dict(os.environ, {
            "GITHUB_REPOSITORY": C.REPO, "GITHUB_EVENT_NAME": "push",
            "GITHUB_REF": "refs/heads/work/release-cleanup-20261212",
            "GITHUB_TOKEN": "not-a-real-token",
        })
        self.environment.start()
        self.network = patch("urllib.request.OpenerDirector.open",
                             side_effect=AssertionError("Authenticated network is forbidden in cleanup tests"))
        self.network.start()
        self.addCleanup(self.environment.stop)
        self.addCleanup(self.network.stop)

    def blocked(self, fixture):
        with self.assertRaises((ValueError, RuntimeError)):
            fixture.invoke()
        self.assertEqual(fixture.deleted, [])

    def test_unfilled_release_and_receipt_fail_before_api_initialization(self):
        for missing in ("release_id", "receipt_sha256"):
            with self.subTest(missing=missing):
                f = Fixture()
                f.cfg["latest"][missing] = None if missing == "release_id" else ""
                with patch.object(C, "Github") as constructor:
                    with self.assertRaises(ValueError):
                        C.main(f.cfg, apply=True)
                    constructor.assert_not_called()

    def test_missing_successful_publication_or_wrong_source_blocks(self):
        for field, value in (("status", "in_progress"), ("conclusion", "failure"),
                             ("head_sha", "d" * 40), ("head_branch", "unreviewed")):
            with self.subTest(field=field):
                f = Fixture()
                f.run[field] = value
                self.blocked(f)
        f = Fixture()
        f.job["conclusion"] = "failure"
        self.blocked(f)

    def test_wrong_latest_draft_or_tag_blocks(self):
        for field, value in (("draft", True), ("tag_name", "cheats-v1.8.5.7"),
                             ("target_commitish", "d" * 40)):
            with self.subTest(field=field):
                f = Fixture()
                f.releases[f.latest_id][field] = value
                self.blocked(f)
        f = Fixture()
        f.references["refs/tags/cheats-v1.8.5.6"] = ("commit", "d" * 40)
        self.blocked(f)

    def test_changed_receipt_source_blocks_even_with_matching_hash(self):
        f = Fixture()
        f.report["source_sha"] = "d" * 40
        f.refresh_receipt()
        self.blocked(f)

    def test_mismatched_package_hash_blocks(self):
        f = Fixture()
        f.releases[f.latest_id]["assets"][0]["digest"] = "sha256:" + "0" * 64
        self.blocked(f)

    def test_changed_feed_hash_blocks(self):
        f = Fixture()
        f.feed_hash_override = "0" * 64
        self.blocked(f)

    def test_changed_feed_dependency_blocks(self):
        f = Fixture()
        f.manifests["version.json"]["url"] = Fixture.url("cheats-v1.8.5.2", "obsolete.zip")
        self.blocked(f)

    def test_changed_inventory_or_unexpected_release_blocks(self):
        f = Fixture()
        first = f.cfg["delete_releases"][0]["id"]
        f.releases[first]["assets"][0]["size"] += 1
        self.blocked(f)
        f = Fixture()
        f.releases[990000099] = copy.deepcopy(f.releases[f.latest_id])
        f.releases[990000099]["id"] = 990000099
        self.blocked(f)

    def test_git_ref_change_before_first_delete_blocks(self):
        f = Fixture()
        f.before_second_refs = lambda: f.references.update({"refs/heads/concurrent": ("commit", "e" * 40)})
        self.blocked(f)

    def test_live_asset_selected_for_deletion_is_rejected(self):
        f = Fixture()
        stable = next(r for r in f.cfg["retained_releases"] if r["tag_name"] == "cheats-stable")
        model = next(a for a in stable["assets"] if a["name"].startswith("phonon-model-"))
        stable["delete_asset_ids"].append(model["id"])
        self.blocked(f)

    def test_unprotected_candidate_seed_or_manifest_target_blocks(self):
        f = Fixture()
        f.cfg["candidate_seed"] = Fixture.url("cheats-v1.8.5.2", "old-seed.zip")
        self.blocked(f)
        f = Fixture()
        obsolete = f.cfg["delete_releases"][0]["assets"][0]["browser_download_url"]
        f.cfg["live_dependencies"][0] = obsolete
        f.manifests["version.json"]["url"] = obsolete
        self.blocked(f)

    def test_default_and_explicit_preview_make_no_deletions(self):
        f = Fixture()
        with patch.object(C, "Github", side_effect=f.constructor), \
                patch.object(C, "public_json", side_effect=f.public_json), redirect_stdout(io.StringIO()):
            C.main(f.cfg)
        self.assertEqual(f.deleted, [])
        f.invoke(apply=False)
        self.assertEqual(f.deleted, [])

    def test_successful_preview_then_thirteen_deletions_preserves_dependencies_and_refs(self):
        f = Fixture()
        original_refs = copy.deepcopy(f.references)
        newest = copy.deepcopy(f.releases[f.latest_id])
        f.invoke(apply=False)
        self.assertEqual(f.deleted, [])
        f.invoke(apply=True)
        self.assertEqual(len(f.deleted), 13)
        self.assertEqual(len(set(f.deleted)), 13)
        self.assertEqual(f.references, original_refs)
        self.assertEqual(f.releases[f.latest_id], newest)
        self.assertEqual(set(f.releases), {f.latest_id, 478267942, 469026240})
        self.assertEqual({a["name"] for a in f.releases[478267942]["assets"]}, {C.CORE4})
        self.assertEqual({a["name"] for a in f.releases[469026240]["assets"]}, C.STABLE_NAMES)

    def test_change_after_first_delete_stops_before_second(self):
        for change in ("ref", "inventory"):
            with self.subTest(change=change):
                f = Fixture()
                def mutate():
                    if change == "ref":
                        f.references["refs/heads/changed"] = ("commit", "e" * 40)
                    else:
                        f.releases[469026240]["assets"][0]["size"] += 1
                f.after_delete = mutate
                with self.assertRaises(ValueError):
                    f.invoke()
                self.assertEqual(len(f.deleted), 1)
                self.assertEqual({a["name"] for a in f.releases[f.latest_id]["assets"]},
                                 {"release-receipt.json"} | {"PuertoBravo-cheats-v1.8.5.6-" + k + ".zip"
                                                            for k in ("windows-x64", "portable", "source")})

    def test_only_exact_allowlisted_delete_endpoints(self):
        allowed = C.PREFIX + "/releases/478378283"
        api = C.Github({allowed})
        api.opener = Mock()
        api.opener.open.return_value = Response()
        api.call(allowed, method="DELETE")
        self.assertEqual(api.opener.open.call_count, 1)
        bad = [
            (C.PREFIX + "/git/refs/tags/cheats-v1.8.5.5", "DELETE"),
            (C.PREFIX + "/releases/469026240", "DELETE"),
            (C.PREFIX + "/releases/assets/865748763", "DELETE"),
            (allowed + "?cleanup_tag=true", "DELETE"),
            ("/repos/other/repository/releases/478378283", "DELETE"),
            (allowed, "PATCH"), (allowed, "POST"),
        ]
        for path, method in bad:
            with self.subTest(path=path, method=method):
                with self.assertRaises(ValueError):
                    api.call(path, method=method)
                self.assertEqual(api.opener.open.call_count, 1)

    def test_public_json_verifies_actual_bytes_size_hash_and_redirect(self):
        raw = b'{"version":"example"}'
        asset = {"browser_download_url": Fixture.url("cheats-stable", "version.json"),
                 "size": len(raw), "digest": "sha256:" + C.sha(raw)}
        with patch.object(C.urllib.request, "urlopen", return_value=Response(raw)):
            data, digest = C.public_json(asset, 100)
            self.assertEqual(data, {"version": "example"})
            self.assertEqual(digest, C.sha(raw))
        for wrong in (dict(asset, size=len(raw) + 1), dict(asset, digest="sha256:" + "0" * 64)):
            with patch.object(C.urllib.request, "urlopen", return_value=Response(raw)):
                with self.assertRaises(ValueError):
                    C.public_json(wrong, 100)
        with patch.object(C.urllib.request, "urlopen", return_value=Response(raw, "https://untrusted.invalid/data")):
            with self.assertRaises(ValueError):
                C.public_json(asset, 100)

    def test_import_and_standalone_entry_never_apply(self):
        namespace = {"__name__": "isolated_cleanup_import"}
        with patch.object(C.urllib.request, "urlopen", side_effect=AssertionError("Import attempted network")):
            exec(compile(C.REVIEWED_SCRIPT, "reviewed-cleanup.py", "exec"), namespace)
            self.assertTrue(callable(namespace["main"]))
            with self.assertRaises(SystemExit):
                exec(compile(C.REVIEWED_SCRIPT, "reviewed-cleanup.py", "exec"), {"__name__": "__main__"})

    def test_wrong_execution_context_blocks(self):
        f = Fixture()
        with patch.dict(os.environ, {"GITHUB_REF": "refs/heads/work/release-cleanup-prep-20261212"}):
            self.blocked(f)
