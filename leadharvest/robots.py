"""Dedicated robots.txt awareness check, run before scraping begins.

If the target site's robots.txt disallows scraping the requested path,
the caller should stop and report this clearly rather than proceed.
If robots.txt itself cannot be retrieved (network issue), we fail open
and proceed with a logged warning -- a transient problem checking
robots.txt should not make the whole tool unusable. See CLAUDE.md and
the README's Ethical Scraping section for the reasoning.
"""

import logging
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

from leadharvest.fetcher import USER_AGENT, FetchError, NotFoundError, fetch

logger = logging.getLogger(__name__)


class RobotsDisallowedError(Exception):
    """Raised when robots.txt explicitly disallows scraping the target URL."""


def is_allowed(target_url: str) -> bool:
    """Return True if scraping target_url is allowed by its site's robots.txt.

    Fails open (returns True, with a warning logged) if robots.txt cannot be
    retrieved due to a network problem. A 404 for robots.txt is treated as
    "no restrictions published," which also allows scraping, per convention.
    """
    parsed = urlparse(target_url)
    robots_url = urljoin(f"{parsed.scheme}://{parsed.netloc}", "/robots.txt")

    parser = RobotFileParser()
    try:
        response = fetch(robots_url)
    except NotFoundError:
        logger.info("No robots.txt found at %s -- treating scraping as allowed.", robots_url)
        return True
    except FetchError as exc:
        logger.warning(
            "Could not retrieve robots.txt at %s (%s); proceeding cautiously.", robots_url, exc
        )
        return True

    parser.parse(response.text.splitlines())
    return parser.can_fetch(USER_AGENT, target_url)


def check(target_url: str) -> None:
    """Raise RobotsDisallowedError if robots.txt disallows target_url."""
    if not is_allowed(target_url):
        raise RobotsDisallowedError(
            f"Scraping is not permitted by robots.txt for {target_url}."
        )
