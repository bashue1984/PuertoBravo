"""Bounded release manifests use only our public path and never forward credentials."""
import hashlib
import http.client
import io
import json
import urllib.error

import pytest

pytestmark = pytest.mark.unit

from herramientas.github_actualizacion_comunidad import ApiError, Github, PREFIX


PUBLIC = "https://github.com/bashue1984/PuertoBravo/releases/download/v1.8.5.2/manifest.json"
CDN = "https://release-assets.githubusercontent.com/github-production-release-asset/manifest?signature=example"
TOKEN = "dummy-publication-token"


class Response(io.BytesIO):
    def __init__(self, data, chunk_size=None):
        super().__init__(data)
        self.chunk_size = chunk_size
        self.read_sizes = []
        self.bytes_read = 0

    def read(self, amount=-1):
        self.read_sizes.append(amount)
        assert amount > 0, "Network reads must be bounded"
        if self.chunk_size is not None:
            amount = min(amount, self.chunk_size)
        data = super().read(amount)
        self.bytes_read += len(data)
        return data


class Opener:
    def __init__(self, *results):
        self.results = list(results)
        self.requests = []

    def open(self, request, timeout):
        assert timeout == 300
        self.requests.append(request)
        result = self.results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


def redirect(url, code=302):
    return urllib.error.HTTPError(PUBLIC, code, "Redirect", {"Location": url}, io.BytesIO())


def unauthenticated(request):
    assert request.get_header("Authorization") is None
    assert not any(k.lower() == "x-github-api-version" for k in request.headers)
    assert TOKEN not in repr(request.headers)
    assert request.get_header("User-agent") == "PuertoBravo-release-verifier"


def test_asset_bytes_authenticate_only_the_api_and_read_fragmented_body():
    response = Response(b'{"version":"1.8.5.2"}', chunk_size=3)
    first = redirect(CDN)
    second = redirect("https://objects.githubusercontent.com/path?signature=second", 307)
    opener = Opener(first, second, response)
    client = Github(TOKEN, opener)
    assert client.download_bytes(123) == b'{"version":"1.8.5.2"}'
    api, *redirected = opener.requests
    assert api.full_url == "https://api.github.com" + PREFIX + "/releases/assets/123"
    assert api.get_header("Authorization") == "Bearer " + TOKEN
    assert api.get_header("Accept") == "application/octet-stream"
    for request in redirected:
        unauthenticated(request)
        assert request.get_header("Accept") is None
    assert first.fp.closed and second.fp.closed and response.closed
    assert max(response.read_sizes) <= 64 * 1024


@pytest.mark.parametrize("redirected", [False, True])
def test_public_bytes_never_send_the_token_even_on_the_initial_request(redirected):
    response = Response(b"{}")
    opener = Opener(*([redirect(CDN)] if redirected else []), response)
    assert Github(TOKEN, opener).public_bytes(PUBLIC, max_bytes=2) == b"{}"
    assert opener.requests[0].full_url == PUBLIC
    assert all(request.get_method() == "GET" for request in opener.requests)
    for request in opener.requests:
        unauthenticated(request)
    assert response.closed


@pytest.mark.parametrize("method", ["download_bytes", "public_bytes"])
def test_manifest_limit_reads_only_one_extra_byte_and_closes_the_response(method):
    response = Response(b"x" * 1000, chunk_size=4)
    opener = Opener(response)
    argument = 123 if method == "download_bytes" else PUBLIC
    with pytest.raises(ValueError, match="Oversized release manifest"):
        getattr(Github(TOKEN, opener), method)(argument, max_bytes=10)
    assert response.bytes_read == 11
    assert response.closed


@pytest.mark.parametrize("method", ["download_bytes", "public_bytes"])
def test_default_manifest_limit_is_256_kib(method):
    response = Response(b"x" * (256 * 1024 + 1))
    argument = 123 if method == "download_bytes" else PUBLIC
    with pytest.raises(ValueError, match="Oversized release manifest"):
        getattr(Github(TOKEN, Opener(response)), method)(argument)
    assert response.bytes_read == 256 * 1024 + 1
    assert response.closed


@pytest.mark.parametrize("limit", [0, -1, True, 1.5, "10"])
def test_invalid_size_limits_fail_before_a_request(limit):
    opener = Opener()
    client = Github(TOKEN, opener)
    for method, argument in ((client.download_bytes, 123), (client.public_bytes, PUBLIC)):
        with pytest.raises(ValueError, match="positive integer"):
            method(argument, max_bytes=limit)
    assert not opener.requests


@pytest.mark.parametrize("url", [
    "https://github.com/other/PuertoBravo/releases/download/v1/manifest.json",
    "https://github.com/bashue1984/other/releases/download/v1/manifest.json",
    "https://github.com/bashue1984/PuertoBravo/releases/latest/download/manifest.json",
    "https://github.com/bashue1984/PuertoBravo/blob/main/manifest.json",
    "https://github.com/bashue1984/PuertoBravo/releases/download/v1/",
    "https://github.com/bashue1984/PuertoBravo/releases/download/v1/dir/manifest.json",
    "https://github.com/bashue1984/PuertoBravo/releases/download/../manifest.json",
    "https://github.com/bashue1984/PuertoBravo/releases/download/%2e%2e/manifest.json",
    "https://github.com/bashue1984/PuertoBravo/releases/download/v1/%252e%252e",
    "https://github.com/bashue1984/PuertoBravo/releases/download/v1/%2e%2e%2fmanifest.json",
    "https://github.com/bashue1984/PuertoBravo/releases/download/v1/%5cmanifest.json",
    "https://github.com/bashue1984/PuertoBravo/releases/download/v1/%00manifest.json",
    "https://github.com/bashue1984/PuertoBravo/releases/download/v1/%FF",
    "https://github.com/bashue1984/PuertoBravo/releases/download/v1/manifest.json?other=1",
    "https://github.com/bashue1984/PuertoBravo/releases/download/v1/manifest.json#other",
    PUBLIC.replace("https:", "http:"),
    PUBLIC.replace("github.com", "github.com.example.net"),
    PUBLIC.replace("github.com", "user:password@github.com"),
    PUBLIC.replace("github.com", "github.com:444"),
    PUBLIC.replace("github.com", "github.com:invalid"),
    "\n" + PUBLIC,
])
def test_foreign_paths_and_ambiguous_public_urls_never_reach_the_network(url):
    opener = Opener()
    with pytest.raises(ValueError, match="fixed community repository"):
        Github(TOKEN, opener).public_bytes(url)
    assert not opener.requests


@pytest.mark.parametrize("target", [
    "http://release-assets.githubusercontent.com/file",
    "https://example.net/file",
    "https://api.github.com/repos/bashue1984/PuertoBravo/releases/assets/123",
    "https://github.com/bashue1984/PuertoBravo/releases/download/v1/file",
    "https://release-assets.githubusercontent.com.example.net/file",
    "https://user:password@release-assets.githubusercontent.com/file",
    "https://release-assets.githubusercontent.com:444/file",
    "https://release-assets.githubusercontent.com:invalid/file",
])
@pytest.mark.parametrize("method", ["download_bytes", "public_bytes", "download_hash"])
def test_untrusted_redirects_are_closed_and_never_followed(target, method):
    error = redirect(target)
    opener = Opener(error)
    client = Github(TOKEN, opener)
    with pytest.raises(ValueError, match="Untrusted release download redirect"):
        if method == "download_hash":
            client.download_hash(123, 2)
        else:
            getattr(client, method)(123 if method == "download_bytes" else PUBLIC)
    assert len(opener.requests) == 1 and error.fp.closed


def test_redirect_limit_does_not_forward_credentials_or_make_a_fifth_request():
    errors = [redirect(CDN) for _ in range(4)]
    opener = Opener(*errors)
    with pytest.raises(RuntimeError, match="Too many release download redirects"):
        Github(TOKEN, opener).download_bytes(123)
    assert len(opener.requests) == 4
    assert all(error.fp.closed for error in errors)
    for request in opener.requests[1:]:
        unauthenticated(request)


def test_download_hash_keeps_exact_length_and_sha256_behavior():
    payload = b"release-data" * 100000
    response = Response(payload, chunk_size=12345)
    opener = Opener(redirect(CDN), response)
    assert Github(TOKEN, opener).download_hash(123, len(payload)) == hashlib.sha256(payload).hexdigest()
    assert opener.requests[0].get_header("Authorization") == "Bearer " + TOKEN
    unauthenticated(opener.requests[1])
    assert response.closed


@pytest.mark.parametrize("expected, message", [
    (2, "larger than expected"),
    (4, "wrong length"),
])
def test_download_hash_still_rejects_wrong_asset_lengths(expected, message):
    response = Response(b"abc")
    with pytest.raises(ValueError, match=message):
        Github(TOKEN, Opener(response)).download_hash(123, expected)
    assert response.closed


def test_metadata_patch_still_uses_authenticated_json():
    response = Response(b'{"name":"manifest.backup.json"}')
    opener = Opener(response)
    client = Github(TOKEN, opener)
    result = client.json("PATCH", PREFIX + "/releases/assets/123", {"name": "manifest.backup.json"})
    assert result == {"name": "manifest.backup.json"}
    request = opener.requests[0]
    assert request.get_method() == "PATCH"
    assert request.get_header("Authorization") == "Bearer " + TOKEN
    assert json.loads(request.data) == result


def test_non_redirect_http_failure_keeps_the_existing_sanitized_error():
    error = urllib.error.HTTPError(PUBLIC, 403, "Do not expose response text", {}, io.BytesIO())
    with pytest.raises(ApiError) as caught:
        Github(TOKEN, Opener(error)).public_bytes(PUBLIC)
    assert caught.value.status == 403
    assert str(caught.value) == "GitHub request failed with HTTP status 403"


@pytest.mark.parametrize("method", ["download_bytes", "public_bytes", "download_hash"])
def test_protocol_body_failures_are_sanitized_and_close_the_response(method):
    secret = "not-a-real-token; https://cdn.invalid/file?signature=private"
    class BrokenResponse(Response):
        def read(self, amount=-1):
            raise http.client.IncompleteRead(secret.encode(), 100)
    response = BrokenResponse(b"")
    client = Github(TOKEN, Opener(response))
    argument = PUBLIC if method == "public_bytes" else 123
    kwargs = {"expected_bytes": 10} if method == "download_hash" else {"max_bytes": 256}
    with pytest.raises(RuntimeError, match="^GitHub transport failed$") as caught:
        getattr(client, method)(argument, **kwargs)
    assert secret not in str(caught.value) and response.closed


def test_protocol_open_failure_is_sanitized_without_response_contents():
    opener = Opener(http.client.BadStatusLine("sensitive signed redirect query"))
    with pytest.raises(RuntimeError, match="^GitHub transport failed$") as caught:
        Github(TOKEN, opener).public_bytes(PUBLIC)
    assert "sensitive" not in str(caught.value)
