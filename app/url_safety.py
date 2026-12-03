"""URL validation and SSRF protection. Pure stdlib so it can be unit-tested in isolation."""

import ipaddress
import socket
from urllib.parse import urlsplit

MAX_URL_LENGTH = 2048
ALLOWED_SCHEMES = {"http", "https"}


class UnsafeURLError(ValueError):
    pass


def validate_url(url: str, blocked_domains: set[str] | None = None) -> str:
    """Syntactic checks only (no network). Returns the stripped URL or raises UnsafeURLError."""
    url = url.strip()
    if not url or len(url) > MAX_URL_LENGTH:
        raise UnsafeURLError(f"URL must be 1-{MAX_URL_LENGTH} characters")
    parts = urlsplit(url)
    if parts.scheme.lower() not in ALLOWED_SCHEMES:
        raise UnsafeURLError("Only http and https URLs are allowed")
    if parts.username or parts.password:
        raise UnsafeURLError("URLs with embedded credentials are not allowed")
    host = (parts.hostname or "").lower().rstrip(".")
    if not host:
        raise UnsafeURLError("URL must include a hostname")
    for domain in blocked_domains or set():
        if host == domain or host.endswith("." + domain):
            raise UnsafeURLError("This domain is blocked")
    return url


def is_public_ip(ip: str) -> bool:
    addr = ipaddress.ip_address(ip)
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
        addr = addr.ipv4_mapped  # ::ffff:127.0.0.1 must be judged as 127.0.0.1
    # is_global excludes private, loopback, link-local (e.g. cloud metadata 169.254.169.254) and reserved ranges
    return addr.is_global and not addr.is_multicast


def assert_resolves_public(host: str) -> None:
    """Blocking DNS lookup; call via asyncio.to_thread. Every resolved address must be public."""
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror as exc:
        raise UnsafeURLError("Hostname does not resolve") from exc
    ips = {info[4][0] for info in infos}
    if not ips or not all(is_public_ip(ip) for ip in ips):
        raise UnsafeURLError("URL points to a private or reserved network address")
