"""Local-only request guard. The demo servers bind to 127.0.0.1, but a web page you visit could still make your
browser POST to them (cross-site request) or point a hostname at 127.0.0.1 (DNS rebinding). Accept only
requests whose Host and Origin are localhost-style names."""
from urllib.parse import urlparse

LOCAL = {"localhost", "127.0.0.1", "::1", "[::1]"}


def _local(host):
    h = (host or "").split(":")[0].lower() if not (host or "").startswith("[") else (host or "").split("]")[0] + "]"
    return h in LOCAL or h.endswith(".localhost")


def request_allowed(headers):
    if not _local(headers.get("Host")):
        return False
    origin = headers.get("Origin")
    if origin and origin != "null":
        return _local(urlparse(origin).netloc)
    return origin is None
