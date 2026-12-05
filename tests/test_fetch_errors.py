import pytest

from app import fetch_errors as fe


@pytest.mark.parametrize("status", [401, 403])
def test_blocked_is_permanent_and_names_the_site(status):
    err = fe.for_http_status(status, "www.marvel.com")
    assert err.permanent
    assert "www.marvel.com blocks automated visitors" in err.message


@pytest.mark.parametrize("status", [404, 410, 451])
def test_gone_pages_are_permanent(status):
    assert fe.for_http_status(status, "example.com").permanent


@pytest.mark.parametrize("status", [429, 500, 502, 503])
def test_busy_or_broken_sites_can_be_retried(status):
    assert not fe.for_http_status(status, "example.com").permanent


def test_network_problems_can_be_retried():
    assert not fe.for_timeout("example.com").permanent
    assert not fe.for_connection("example.com").permanent
    assert not fe.for_tls("example.com").permanent


def test_unreadable_content_is_permanent():
    assert fe.for_unreadable_content().permanent
