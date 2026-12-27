"""The only way the migration feature reaches the network.

HTTPS only, allow-listed hosts only, public addresses only (checked again on
every redirect, and the connection is made to the address that was checked),
with size and time limits.
"""
import http.client
import ipaddress
import os
import socket
import ssl
import time
import urllib.request
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit

from services.migration.errors import UpstreamError

MAX_BYTES = 50 * 1024 * 1024
TIMEOUT = 30
BASE_HOSTS = frozenset({
    "pypi.org", "files.pythonhosted.org", "github.com",
    "api.github.com", "raw.githubusercontent.com",
})


class NotFound(UpstreamError):
    pass


def check_url(url: str, extra_hosts=()) -> str:
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    if parts.scheme != "https" or parts.username or parts.port not in (None, 443):
        raise UpstreamError(f"Refused a non-HTTPS or non-standard URL: {url[:200]}")
    if host not in BASE_HOSTS and host not in extra_hosts:
        raise UpstreamError(f"Refused a host that is not allowed: {host[:100]}")
    return host


def public_address(host: str) -> str:
    try:
        infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except OSError as error:
        raise UpstreamError(f"Could not resolve {host}.") from error
    addresses = [info[4][0] for info in infos]
    if not addresses or not all(ipaddress.ip_address(a.split("%")[0]).is_global for a in addresses):
        raise UpstreamError(f"Refused {host}: it resolves to a private or reserved address.")
    return addresses[0]


class _Connection(http.client.HTTPSConnection):
    def connect(self):
        if self._tunnel_host:  # behind a configured proxy, which does the DNS lookup
            return super().connect()
        sock = socket.create_connection((public_address(self.host), self.port), self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=self.host)


class _Handler(urllib.request.HTTPSHandler):
    def https_open(self, request):
        return self.do_open(_Connection, request, context=ssl.create_default_context())


class _Redirects(urllib.request.HTTPRedirectHandler):
    def __init__(self, hosts):
        self.hosts = hosts

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl, self.hosts)
        public_address(urlsplit(newurl).hostname)
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and urlsplit(newurl).hostname != urlsplit(req.full_url).hostname:
            new.remove_header("Authorization")
        return new


def _open(request, hosts):
    opener = urllib.request.build_opener(_Handler(), _Redirects(hosts))
    return opener.open(request, timeout=TIMEOUT)


def fetch(url: str, extra_hosts=(), limit: int = MAX_BYTES) -> bytes:
    host = check_url(url, extra_hosts)
    public_address(host)
    headers = {"User-Agent": "Clarion"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and host == "api.github.com":
        headers["Authorization"] = f"Bearer {token}"
    for attempt in range(3):
        try:
            with _open(urllib.request.Request(url, headers=headers), extra_hosts) as response:
                data = response.read(limit + 1)
            break
        except HTTPError as error:
            if error.code == 404:
                raise NotFound(f"Not found: {url}") from error
            if error.code in (403, 429) and error.headers.get("X-RateLimit-Remaining") == "0":
                raise UpstreamError("GitHub rate limit reached. Set GITHUB_TOKEN.") from error
            if error.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise UpstreamError(f"{host} returned HTTP {error.code}.") from error
        except (URLError, TimeoutError, OSError, http.client.HTTPException) as error:
            if attempt == 2:
                raise UpstreamError(f"Could not reach {host}.") from error
        time.sleep(0.5 * 2 ** attempt)
    if len(data) > limit:
        raise UpstreamError(f"Download is larger than {limit // (1024 * 1024)} MB.")
    return data
