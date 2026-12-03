import pytest

from app.url_safety import UnsafeURLError, is_public_ip, validate_url


@pytest.mark.parametrize(
    "url",
    ["https://example.com", "http://example.com/path?q=1", "  https://sub.example.org/a  "],
)
def test_accepts_normal_urls(url):
    assert validate_url(url) == url.strip()


@pytest.mark.parametrize(
    "url",
    [
        "ftp://example.com",
        "javascript:alert(1)",
        "file:///etc/passwd",
        "https://user:pass@example.com",
        "https://",
        "https://example.com/" + "a" * 3000,
    ],
)
def test_rejects_unsafe_urls(url):
    with pytest.raises(UnsafeURLError):
        validate_url(url)


def test_blocklist_matches_domain_and_subdomains():
    blocked = {"evil.com"}
    with pytest.raises(UnsafeURLError):
        validate_url("https://evil.com/x", blocked)
    with pytest.raises(UnsafeURLError):
        validate_url("https://login.evil.com/x", blocked)
    assert validate_url("https://notevil.com/x", blocked)


@pytest.mark.parametrize(
    "ip",
    ["127.0.0.1", "10.0.0.5", "192.168.1.1", "172.16.0.1", "169.254.169.254", "::1", "::ffff:127.0.0.1", "0.0.0.0"],
)
def test_private_and_reserved_ips_are_not_public(ip):
    assert not is_public_ip(ip)


@pytest.mark.parametrize("ip", ["8.8.8.8", "1.1.1.1", "2606:4700:4700::1111"])
def test_public_ips(ip):
    assert is_public_ip(ip)
