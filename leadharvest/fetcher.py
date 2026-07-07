"""Reusable, polite HTTP fetch layer used by every adapter.

Provides retries with exponential backoff for transient failures, a
custom User-Agent, and timeout handling. Callers are responsible for
applying a delay *between* page fetches (see pagination.py) -- this
module only concerns itself with a single request's reliability.
"""

import logging
import random
import time

import httpx

logger = logging.getLogger(__name__)

USER_AGENT = "LeadHarvestBot/0.1 (+https://github.com/; educational scraping project)"
DEFAULT_TIMEOUT = 10.0

MAX_ATTEMPTS = 4
BACKOFF_BASE = 1.0
BACKOFF_CAP = 8.0
JITTER_RATIO = 0.2

RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
BLOCKED_STATUS_CODES = {401, 403}


class FetchError(Exception):
    """Raised when a URL could not be fetched after all reasonable attempts."""


class NotFoundError(FetchError):
    """Raised for an HTTP 404 response. Callers may treat this as a meaningful signal
    (e.g. "no more catalog pages") rather than a hard failure."""


def _backoff_delay(attempt: int) -> float:
    base = min(BACKOFF_BASE * (2 ** (attempt - 1)), BACKOFF_CAP)
    jitter = base * JITTER_RATIO
    return base + random.uniform(-jitter, jitter)


def fetch(url: str, *, timeout: float = DEFAULT_TIMEOUT) -> httpx.Response:
    """Fetch a URL with retries and backoff. Returns the response on success.

    Raises NotFoundError for HTTP 404 (no retry -- retrying won't change a 404).
    Raises FetchError for blocked responses (401/403, no retry) or once retries
    are exhausted for transient errors (timeouts, connection issues, 5xx, 429).
    """
    headers = {"User-Agent": USER_AGENT}
    last_error: Exception | None = None

    for attempt in range(1, MAX_ATTEMPTS + 1):
        logger.debug("Fetching %s (attempt %d/%d).", url, attempt, MAX_ATTEMPTS)
        try:
            response = httpx.get(url, headers=headers, timeout=timeout, follow_redirects=True)
        except (httpx.TimeoutException, httpx.ConnectError, httpx.RemoteProtocolError) as exc:
            last_error = exc
            logger.warning("Fetch attempt %d/%d for %s failed: %s", attempt, MAX_ATTEMPTS, url, exc)
            if attempt < MAX_ATTEMPTS:
                time.sleep(_backoff_delay(attempt))
                continue
            raise FetchError(f"Could not reach {url} after {MAX_ATTEMPTS} attempts: {exc}") from exc

        if response.status_code == 404:
            raise NotFoundError(f"{url} returned 404 Not Found.")

        if response.status_code in BLOCKED_STATUS_CODES:
            raise FetchError(
                f"{url} returned HTTP {response.status_code}. The site may be blocking this request."
            )

        if response.status_code in RETRYABLE_STATUS_CODES:
            last_error = FetchError(f"{url} returned HTTP {response.status_code}.")
            logger.warning(
                "Fetch attempt %d/%d for %s got HTTP %d (temporary), will retry.",
                attempt, MAX_ATTEMPTS, url, response.status_code,
            )
            if attempt < MAX_ATTEMPTS:
                time.sleep(_backoff_delay(attempt))
                continue
            raise FetchError(
                f"{url} kept returning HTTP {response.status_code} after {MAX_ATTEMPTS} attempts."
            )

        if response.is_success:
            return response

        raise FetchError(f"{url} returned unexpected HTTP {response.status_code}.")

    raise FetchError(f"Could not fetch {url}: {last_error}")
