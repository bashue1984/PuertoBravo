"""Minimal GitHub release transport; credentials never follow redirects."""
import hashlib
import http.client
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


def _read(response, size):
    try:
        return response.read(size)
    except (OSError, http.client.HTTPException):
        raise RuntimeError("GitHub transport failed") from None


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
        except (OSError, urllib.error.URLError, http.client.HTTPException):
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
            data = _read(response, 32 * 1024 * 1024 + 1)
        if len(data) > 32 * 1024 * 1024:
            raise ValueError("Oversized GitHub API response")
        return json.loads(data)

    def upload(self, release_id, path):
        path = Path(path)
        route = PREFIX + "/releases/" + str(int(release_id)) + "/assets?name=" + urllib.parse.quote(path.name, safe="")
        with path.open("rb") as stream:
            request = self._request("POST", route, stream=stream, length=path.stat().st_size, upload=True)
            with self._open(request) as response:
                data = _read(response, 1024 * 1024 + 1)
        if len(data) > 1024 * 1024:
            raise ValueError("Oversized asset response")
        return json.loads(data)

    def _download_response(self, request):
        for _ in range(4):
            try:
                return self._open(request)
            except urllib.error.HTTPError as error:
                location = error.headers.get("Location", "")
                error.close()
                try:
                    parsed = urllib.parse.urlparse(location)
                    trusted = (parsed.scheme == "https" and parsed.hostname in DOWNLOAD_HOSTS
                               and not parsed.username and not parsed.password
                               and parsed.port in (None, 443))
                except ValueError:
                    trusted = False
                if not trusted:
                    raise ValueError("Untrusted release download redirect") from None
                # A fresh request deliberately omits Authorization and API headers.
                request = urllib.request.Request(location, headers={"User-Agent": "PuertoBravo-release-verifier"})
        raise RuntimeError("Too many release download redirects")

    def _asset_request(self, asset_id):
        route = PREFIX + "/releases/assets/" + str(int(asset_id))
        request = self._request("GET", route)
        request.add_header("Accept", "application/octet-stream")
        return request

    def _download_bytes(self, request, max_bytes):
        if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes <= 0:
            raise ValueError("The manifest size limit must be a positive integer")
        data = bytearray()
        with self._download_response(request) as response:
            while block := _read(response, min(64 * 1024, max_bytes + 1 - len(data))):
                data.extend(block)
                if len(data) > max_bytes:
                    raise ValueError("Oversized release manifest")
        return bytes(data)

    def download_bytes(self, asset_id, max_bytes=256 * 1024):
        """Read a release manifest through the authenticated asset API."""
        return self._download_bytes(self._asset_request(asset_id), max_bytes)

    def public_bytes(self, url, max_bytes=256 * 1024):
        """Read only this repository's exact public release-asset URLs, without credentials."""
        trusted = isinstance(url, str) and bool(url) and not any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in url)
        if trusted:
            try:
                parsed = urllib.parse.urlsplit(url)
                prefix = "/" + REPOSITORY + "/releases/download/"
                trusted = (parsed.scheme == "https" and parsed.hostname == "github.com"
                           and not parsed.username and not parsed.password and parsed.port in (None, 443)
                           and not parsed.query and not parsed.fragment and parsed.path.startswith(prefix))
                if trusted:
                    parts = parsed.path[len(prefix):].split("/")
                    trusted = len(parts) == 2 and all(parts)
                    for part in parts:
                        decoded = urllib.parse.unquote(part, encoding="utf-8", errors="strict")
                        if (decoded in (".", "..") or any(c in decoded for c in ("/", chr(92), "%"))
                                or any(ord(c) < 32 or ord(c) == 127 for c in decoded)):
                            trusted = False
            except (ValueError, UnicodeError):
                trusted = False
        if not trusted:
            raise ValueError("Only exact public assets from the fixed community repository are allowed")
        request = urllib.request.Request(url, headers={"User-Agent": "PuertoBravo-release-verifier"})
        return self._download_bytes(request, max_bytes)

    def download_hash(self, asset_id, expected_bytes):
        response = self._download_response(self._asset_request(asset_id))
        digest, size = hashlib.sha256(), 0
        with response:
            while block := _read(response, 1024 * 1024):
                size += len(block)
                if size > expected_bytes:
                    raise ValueError("Downloaded release asset is larger than expected")
                digest.update(block)
        if size != expected_bytes:
            raise ValueError("Downloaded release asset has the wrong length")
        return digest.hexdigest()
