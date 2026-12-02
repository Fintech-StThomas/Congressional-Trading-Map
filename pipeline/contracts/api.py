"""Cached requests to api.usaspending.gov (public, no key). Award searches are POSTs; recipient profiles are GETs.

Every answer is cached under pipeline/.cache/usaspending/<sha1 of url and body>.json for the max age given
(PT_CACHE_ONLY=1 reuses any cached answer). A 4xx other than 429 is final and cached as {"_status": code}; 429 and
5xx are retried with Retry-After and backoff. Used by candidates.py and run.py; writes only the cache.
"""
from __future__ import annotations

import hashlib
import json
import time
from typing import Any

import requests

from .. import config as K
from ..util import CACHE, RateLimiter, cache_only, retry_after, user_agent

SEARCH = "https://api.usaspending.gov/api/v2/search/spending_by_award/"
RECIPIENT = "https://api.usaspending.gov/api/v2/recipient/{}/"
AWARD_PAGE = "https://www.usaspending.gov/award/{}"
RECIPIENT_PAGE = "https://www.usaspending.gov/recipient/{}/latest"
CACHE_DIR = CACHE / "usaspending"
FIELDS = ["Award ID", "Recipient Name", "Recipient UEI", "recipient_id", "Award Amount", "Base Obligation Date",
          "Awarding Agency", "Awarding Sub Agency", "Description", "generated_internal_id"]

_limiter = RateLimiter(K.CONTRACTS_REQUESTS_PER_SECOND)
_session = requests.Session()


def request(url: str, body: dict[str, Any] | None, max_age: float, *, retries: int = 4, timeout: float = 120) -> dict[str, Any]:
    """POST body (GET when None) to url, through the cache. Raises RuntimeError when every attempt fails."""
    path = CACHE_DIR / (hashlib.sha1((url + json.dumps(body, sort_keys=True)).encode()).hexdigest() + ".json")
    if path.exists() and (cache_only() or time.time() - path.stat().st_mtime < max_age):
        return json.loads(path.read_text())
    last: Exception | None = None
    for attempt in range(retries):
        _limiter.wait()
        try:
            headers = {"User-Agent": user_agent()}
            r = (_session.get(url, headers=headers, timeout=timeout) if body is None
                 else _session.post(url, json=body, headers=headers, timeout=timeout))
            if r.status_code == 429 or r.status_code >= 500:
                last = requests.HTTPError(f"HTTP {r.status_code}")
                time.sleep(min(120.0, max(retry_after(r.headers.get("Retry-After")), 2 * 2 ** attempt)))
                continue
            data = {"_status": r.status_code} if r.status_code >= 400 else r.json()
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_name(path.name + ".tmp")
            tmp.write_text(json.dumps(data))
            tmp.replace(path)
            return data
        except (requests.RequestException, ValueError) as e:
            last = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"USAspending request failed after {retries} attempts: {url}: {last}")


def award_search(text: str, start: str, end: str, max_age: float) -> tuple[list[dict[str, Any]], bool]:
    """Contract awards (CONTRACTS_AWARD_TYPES, at least CONTRACTS_MIN_AWARD) signed start..end whose recipient matches
    the search text (USAspending matches names, UEIs and parent names). Returns (rows, truncated)."""
    rows: list[dict[str, Any]] = []
    for page in range(1, K.CONTRACTS_MAX_PAGES + 1):
        body = {"filters": {"award_type_codes": list(K.CONTRACTS_AWARD_TYPES), "recipient_search_text": [text],
                            "time_period": [{"start_date": start, "end_date": end, "date_type": "date_signed"}],
                            "award_amounts": [{"lower_bound": K.CONTRACTS_MIN_AWARD}]},
                "fields": FIELDS, "limit": 100, "page": page, "sort": "Award ID", "order": "asc"}
        data = request(SEARCH, body, max_age)
        rows += data.get("results") or []
        if not (data.get("page_metadata") or {}).get("hasNext"):
            return rows, False
    return rows, True


def recipient_profile(recipient_id: str) -> dict[str, Any]:
    """USAspending's recipient profile (name, UEI, current parent and the `parents` list); {} when unavailable."""
    try:
        d = request(RECIPIENT.format(recipient_id), None, K.CONTRACTS_HISTORY_MAX_AGE, retries=2, timeout=30)
    except RuntimeError:
        return {}
    return {} if "_status" in d else d
