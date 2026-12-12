"""Polite fetcher for official government pages.

- Refuses any URL that isn't on a government domain.
- Waits between requests to the same host.
- Saves every response with metadata (URL, time, hash) so extraction is
  reproducible and each fact can be traced to what was fetched.
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlencode, urlparse

import httpx

from core.schemas import is_official_url

USER_AGENT = "yojana-mitra/0.1 (open-source scholarship finder; polite crawler)"


class NotOfficialError(ValueError):
    pass


@dataclass
class Fetched:
    url: str
    status: int
    text: str
    content_type: str
    fetched_at: str
    sha256: str


class PoliteFetcher:
    def __init__(self, min_interval: float = 1.0, client: httpx.Client | None = None, sleep=time.sleep) -> None:
        self.min_interval = min_interval
        self.client = client or httpx.Client(
            headers={"User-Agent": USER_AGENT}, timeout=30, follow_redirects=True
        )
        self._last: dict[str, float] = {}
        self._sleep = sleep

    def get(self, url: str, params: dict | None = None) -> Fetched:
        full = f"{url}?{urlencode(params)}" if params else url
        if not is_official_url(full):
            raise NotOfficialError(f"refusing to fetch non-government URL: {full}")
        host = urlparse(full).hostname or ""
        wait = self.min_interval - (time.monotonic() - self._last.get(host, -1e9))
        if wait > 0:
            self._sleep(wait)
        resp = self.client.get(full)
        self._last[host] = time.monotonic()
        if not is_official_url(str(resp.url)):
            raise NotOfficialError(f"redirected off government domains: {resp.url}")
        return Fetched(
            url=str(resp.url),
            status=resp.status_code,
            text=resp.text,
            content_type=resp.headers.get("content-type", ""),
            fetched_at=datetime.now(UTC).isoformat(timespec="seconds"),
            sha256=hashlib.sha256(resp.content).hexdigest(),
        )


def save_raw(fetched: Fetched, path: Path) -> None:
    """Write the body plus a .meta.json sidecar next to it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(fetched.text, encoding="utf-8")
    meta = {k: v for k, v in fetched.__dict__.items() if k != "text"}
    path.with_suffix(path.suffix + ".meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
