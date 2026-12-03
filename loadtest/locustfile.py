"""Redirect-path load test.

Run:  locust -f loadtest/locustfile.py --host http://localhost:8000 --headless -u 200 -r 50 -t 1m
Raise CREATE_RATE_LIMIT_PER_MINUTE in .env first, since setup creates a few links from one IP.
"""

import random

from locust import HttpUser, between, events, task

CODES: list[str] = []


@events.test_start.add_listener
def create_links(environment, **_):
    import httpx

    for i in range(20):
        resp = httpx.post(f"{environment.host}/api/links", json={"url": f"https://example.com/page-{i}"})
        resp.raise_for_status()
        CODES.append(resp.json()["code"])


class Visitor(HttpUser):
    wait_time = between(0, 0.05)

    @task
    def follow_short_link(self):
        self.client.get(f"/{random.choice(CODES)}", allow_redirects=False, name="/[code]")
