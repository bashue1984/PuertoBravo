"""Minimal GitHub release transport; credentials never follow redirects."""
import hashlib
import json
from pathlib import Path
import urllib.error
import urllib.parse
import urllib.request

REPOSITORY = "bashue1984/PuertoBravo"
PREFIX = "/repos/" + REPOSITORY
API = "https://api.github.com"
UPLOADS = "https://uploads.github.com"
DOWNLOAD_HOSTS = {"release-assets.githubusercontent.com", "objects.githubusercontent.com"}


class ApiError(RuntimeError):
    def __init__(self, status):
        self.status = status
        super().__init__("GitHub request failed with HTTP status " + str(status))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Github:
    def __init__(self, token, opener=None):
        if not isinstance(token, str) or not token:
            raise ValueError("The publication token is unavailable")
        self._token = token
        self._opener = opener or urllib.request.build_opener(NoRedirect())

    def _open(self, request):
        try:
            return self._opener.open(request, timeout=300)
        except urllib.error.HTTPError as error:
            if error.code in (301, 302, 303, 307, 308):
                raise
            raise ApiError(error.code) from None
        except (OSError, urllib.error.URLError):
            raise RuntimeError("GitHub transport failed") from None

    def _request(self, method, path, *, payload=None, stream=None, length=None, upload=False):
        decoded = urllib.parse.unquote(urllib.parse.urlparse(path).path)
        if (not path.startswith(PREFIX + "/") or path.startswith("//")
                or chr(92) in path or any(part in (".", "..") for part in decoded.split("/"))):
            raise ValueError("Only the fixed community repository is allowed")
        headers = {"Authorization": "Bearer " + self._token, "User-Agent": "PuertoBravo-release-verifier",
                   "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        data = stream
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if stream is not None:
            headers["Content-Type"] = "application/octet-stream"
            headers["Content-Length"] = str(length)
        return urllib.request.Request((UPLOADS if upload else API) + path, data=data,
                                      headers=headers, method=method)

    def json(self, method, path, payload=None):
        request = self._request(method, path, payload=payload)
        with self._open(request) as response:
            data = response.read(32 * 1024 * 1024 + 1)
        if len(data) > 32 * 1024 * 1024:
            raise ValueError("Oversized GitHub API response")
        return json.loads(data)

    def upload(self, release_id, path):
        path = Path(path)
        route = PREFIX + "/releases/" + str(int(release_id)) + "/assets?name=" + urllib.parse.quote(path.name, safe="")
        with path.open("rb") as stream:
            request = self._request("POST", route, stream=stream, length=path.stat().st_size, upload=True)
            with self._open(request) as response:
                data = response.read(1024 * 1024 + 1)
        if len(data) > 1024 * 1024:
            raise ValueError("Oversized asset response")
        return json.loads(data)

    def download_hash(self, asset_id, expected_bytes):
        route = PREFIX + "/releases/assets/" + str(int(asset_id))
        request = self._request("GET", route)
        request.add_header("Accept", "application/octet-stream")
        for _ in range(4):
            try:
                response = self._open(request)
                break
            except urllib.error.HTTPError as error:
                location = error.headers.get("Location", "")
                error.close()
                parsed = urllib.parse.urlparse(location)
                if (parsed.scheme != "https" or parsed.hostname not in DOWNLOAD_HOSTS
                        or parsed.username or parsed.password or parsed.port not in (None, 443)):
                    raise ValueError("Untrusted release download redirect") from None
                # A fresh request deliberately omits Authorization and API headers.
                request = urllib.request.Request(location, headers={"User-Agent": "PuertoBravo-release-verifier"})
        else:
            raise RuntimeError("Too many release download redirects")
        digest, size = hashlib.sha256(), 0
        with response:
            while block := response.read(1024 * 1024):
                size += len(block)
                if size > expected_bytes:
                    raise ValueError("Downloaded release asset is larger than expected")
                digest.update(block)
        if size != expected_bytes:
            raise ValueError("Downloaded release asset has the wrong length")
        return digest.hexdigest()
