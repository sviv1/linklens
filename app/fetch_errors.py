"""Turn page-fetch failures into plain-language reasons, and decide whether retrying can help.

Pure functions with no dependencies, so they can be unit-tested in isolation.
"""

from dataclasses import dataclass

# Statuses where the site has decided; retrying later won't change the answer.
PERMANENT_STATUSES = {400, 401, 403, 404, 405, 406, 410, 451}


@dataclass
class PageUnavailable(Exception):
    message: str
    permanent: bool

    def __str__(self) -> str:
        return self.message


def for_http_status(status: int, host: str) -> PageUnavailable:
    if status in (401, 403):
        return PageUnavailable(f"{host} blocks automated visitors, so LinkLens can't read this page.", True)
    if status in (404, 410):
        return PageUnavailable(f"This page no longer exists (HTTP {status}).", True)
    if status == 451:
        return PageUnavailable("This page isn't available for legal reasons (HTTP 451).", True)
    if status == 429:
        return PageUnavailable(f"{host} is limiting automated visitors right now. Try again later.", False)
    if status >= 500:
        return PageUnavailable(f"{host} returned a server error (HTTP {status}). Try again later.", False)
    return PageUnavailable(f"{host} refused the request (HTTP {status}).", status in PERMANENT_STATUSES)


def for_timeout(host: str) -> PageUnavailable:
    return PageUnavailable(f"{host} took too long to respond. Try again later.", False)


def for_connection(host: str) -> PageUnavailable:
    return PageUnavailable(f"Couldn't connect to {host}. Try again later.", False)


def for_tls(host: str) -> PageUnavailable:
    return PageUnavailable(
        f"Couldn't verify {host}'s security certificate. On a company network, see certs/README.md.", False
    )


def for_unreadable_content() -> PageUnavailable:
    return PageUnavailable("This link isn't a web page LinkLens can read, such as a PDF, image or video.", True)


def for_unsafe(reason: str) -> PageUnavailable:
    return PageUnavailable(f"LinkLens won't read this page: {reason}", True)
