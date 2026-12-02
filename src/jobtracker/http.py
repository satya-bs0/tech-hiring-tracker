"""Polite HTTP client: clear User-Agent, per-host rate limit, robots.txt, retries."""
from __future__ import annotations

import threading
import time
from typing import Any
from urllib import robotparser
from urllib.parse import urlsplit

import httpx

USER_AGENT = (
    "tech-hiring-tracker/0.1 (+https://github.com/satya-bs0/tech-hiring-tracker; "
    "open-source monthly job statistics; public endpoints only)"
)


class NotFound(Exception):
    """Board does not exist (HTTP 404)."""


class RobotsDisallowed(Exception):
    pass


class Client:
    def __init__(self, min_interval: float = 1.0, timeout: float = 60.0, retries: int = 3):
        self.min_interval = min_interval
        self.retries = retries
        self._http = httpx.Client(
            headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
            timeout=timeout,
            follow_redirects=True,
        )
        self._last: dict[str, float] = {}
        self._host_locks: dict[str, threading.Lock] = {}
        self._meta_lock = threading.Lock()
        self._robots: dict[str, robotparser.RobotFileParser | None] = {}

    def close(self) -> None:
        self._http.close()

    def _lock_for(self, host: str) -> threading.Lock:
        with self._meta_lock:
            return self._host_locks.setdefault(host, threading.Lock())

    def _throttle(self, host: str) -> None:
        with self._lock_for(host):
            wait = self._last.get(host, 0.0) + self.min_interval - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            self._last[host] = time.monotonic()

    def _check_robots(self, url: str) -> None:
        parts = urlsplit(url)
        host = parts.netloc
        with self._meta_lock:
            known = host in self._robots
        if not known:
            rp: robotparser.RobotFileParser | None = None
            try:
                self._throttle(host)
                r = self._http.get(f"{parts.scheme}://{host}/robots.txt", headers={"Accept": "text/plain"})
                if r.status_code == 200 and "<html" not in r.text[:200].lower():
                    rp = robotparser.RobotFileParser()
                    rp.parse(r.text.splitlines())
            except httpx.HTTPError:
                rp = None
            with self._meta_lock:
                self._robots[host] = rp
        rp = self._robots.get(host)
        if rp is not None and not rp.can_fetch(USER_AGENT, url):
            raise RobotsDisallowed(url)

    def request(self, method: str, url: str, **kw: Any) -> httpx.Response:
        self._check_robots(url)
        host = urlsplit(url).netloc
        last_exc: Exception | None = None
        for attempt in range(self.retries):
            self._throttle(host)
            try:
                r = self._http.request(method, url, **kw)
            except httpx.HTTPError as e:
                last_exc = e
                time.sleep(2 ** attempt)
                continue
            if r.status_code == 404:
                raise NotFound(url)
            if r.status_code in (429, 500, 502, 503, 504):
                last_exc = httpx.HTTPStatusError(f"{r.status_code}", request=r.request, response=r)
                retry_after = r.headers.get("Retry-After", "")
                time.sleep(float(retry_after) if retry_after.isdigit() else 2 ** (attempt + 1))
                continue
            r.raise_for_status()
            return r
        raise RuntimeError(f"giving up on {url}: {last_exc}")

    def get_json(self, url: str, **kw: Any) -> Any:
        return self.request("GET", url, **kw).json()

    def post_json(self, url: str, body: dict[str, Any], **kw: Any) -> Any:
        return self.request("POST", url, json=body, **kw).json()
