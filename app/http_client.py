"""Shared HTTP client factory.

On corporate networks, a TLS-inspecting proxy re-signs HTTPS traffic with the company's own root
certificate. Containers don't trust that root, so every outbound HTTPS call fails with
CERTIFICATE_VERIFY_FAILED. Drop the company root certificate (PEM) into ./certs and it is
trusted in addition to the normal public roots. Certificate verification is never turned off.
"""

import glob
import logging
import os
import ssl

import certifi
import httpx

from app.config import settings

log = logging.getLogger("linklens.http")


def build_ssl_context() -> ssl.SSLContext:
    context = ssl.create_default_context(cafile=certifi.where())
    directory = settings.extra_ca_dir
    if directory and os.path.isdir(directory):
        paths = sorted(
            glob.glob(os.path.join(directory, "*.pem"))
            + glob.glob(os.path.join(directory, "*.crt"))
            + glob.glob(os.path.join(directory, "*.cer"))
        )
        for path in paths:
            try:
                context.load_verify_locations(cafile=path)
                log.info("Trusting extra CA certificate %s", os.path.basename(path))
            except (ssl.SSLError, OSError) as exc:
                log.warning("Could not load CA certificate %s: %s", path, exc)
    return context


def new_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(verify=build_ssl_context())
