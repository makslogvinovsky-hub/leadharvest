"""Test-wide network guard: no test may perform a real HTTP request.

Per CLAUDE.md, tests must never make real network calls -- saved fixtures
stand in for live HTTP responses. This blocks httpx at the point every
request eventually goes through, so an accidental network call fails
loudly with a clear message instead of silently hitting the real internet.
"""

import httpx
import pytest


@pytest.fixture(autouse=True)
def block_network(monkeypatch):
    def _blocked_send(self, request, *args, **kwargs):
        raise RuntimeError(
            f"Network access is not allowed in tests, but a test tried to "
            f"request {request.url}. Use a saved fixture in tests/fixtures/ instead."
        )

    monkeypatch.setattr(httpx.Client, "send", _blocked_send)
