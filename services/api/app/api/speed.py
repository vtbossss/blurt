"""Stops one internet address from sending so much that Blurt gets slow for everyone.

The daily limits protect our credits. This protects the server, so it also covers what is free:
opening journals, searching, and recordings that a daily limit would refuse.
"""

import logging
from collections import Counter
from math import ceil
from time import monotonic

from starlette.requests import Request
from starlette.types import ASGIApp, Receive, Scope, Send

from app.api.address import address_of
from app.core.errors import too_fast
from app.services.limits import place

ONE_MINUTE = 60

logger = logging.getLogger(__name__)


class Speed:
    """Counts requests from each internet address.

    Only in memory, so addresses are never saved. It works because we run one backend process.
    """

    def __init__(self, requests: int, recordings: int, recordings_at_once: int) -> None:
        self._requests = requests
        self._recordings = recordings
        self._recordings_at_once = recordings_at_once
        self._minute_began = monotonic()
        # Cleared every minute, so they stay small
        self._asked: Counter[str] = Counter()
        self._sent: Counter[str] = Counter()
        # How many recordings are being worked on right now
        self._working: Counter[str] = Counter()
        self._warned = False

    def wait(self, who: str, *, recording: bool) -> int:
        """How many seconds to wait before asking again, or 0 to go ahead."""
        now = monotonic()
        if now - self._minute_began >= ONE_MINUTE:
            self._minute_began = now
            self._asked.clear()
            self._sent.clear()
            self._warned = False
        self._asked[who] += 1
        too_many = self._asked[who] > self._requests
        if recording and not too_many:
            self._sent[who] += 1
            too_many = self._sent[who] > self._recordings
            if not too_many and self._working[who] >= self._recordings_at_once:
                self._warn()
                return 1
        if not too_many:
            return 0
        self._warn()
        return ceil(self._minute_began + ONE_MINUTE - now)

    def start(self, who: str) -> None:
        self._working[who] += 1

    def finish(self, who: str) -> None:
        self._working[who] -= 1
        if self._working[who] <= 0:
            del self._working[who]

    def _warn(self) -> None:
        # Once a minute, so a flood cannot fill the logs. Never the address
        if not self._warned:
            self._warned = True
            logger.warning("One internet address is sending too much, so we refuse some of it")


class LimitSpeed:
    """Refuses before anything is read from the request, so refusing costs almost nothing."""

    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        # A page can show dozens of covers, and most cost us nothing. So routes/covers.py counts
        # only those that we do not have yet
        if scope["type"] != "http" or scope["path"].startswith("/v1/covers/"):
            await self._app(scope, receive, send)
            return

        speed: Speed = scope["app"].state.speed
        who = place(address_of(Request(scope)))
        recording = scope["method"] == "POST" and scope["path"].endswith(
            ("/entries", "/checks/photo")
        )
        if seconds := speed.wait(who, recording=recording):
            await too_fast(seconds)(scope, receive, send)
            return
        if not recording:
            await self._app(scope, receive, send)
            return
        speed.start(who)
        try:
            await self._app(scope, receive, send)
        finally:
            speed.finish(who)
