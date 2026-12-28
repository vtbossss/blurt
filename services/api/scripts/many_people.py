"""Pretends that many people have the window with everyone's blurts open, and measures the backend.

`make api-many-people`. Free, and never for the live server: it starts a backend of its own, with an
empty database and the fake Sarvam. A laptop is not our server, so the numbers are only a guide. The
work for each request is the best one to compare, because a busy laptop hardly changes it.
"""

import asyncio
import json
import os
import subprocess
import sys
from collections import Counter
from collections.abc import Awaitable
from contextlib import suppress
from time import perf_counter
from uuid import uuid4

ASK_EVERY = 10
SECONDS = 8
PEOPLE = (100, 300, 1000, 2000, 4000)
WRITERS = 60
BLURTS = 200
# In each second, next to everyone who only reads
POSTS, FELT = 1, 3
ADDRESS = ("127.0.0.1", 8123)
TICKS = os.sysconf("SC_CLK_TCK")

type Answer = tuple[int, bytes]


class Phones:
    """Many connections to the backend, as from a proxy. Written by hand, so that this measures the
    backend and not itself."""

    def __init__(self) -> None:
        self._free: list[tuple[asyncio.StreamReader, asyncio.StreamWriter]] = []

    async def ask(self, method: str, path: str, token: str = "", body: object = None) -> Answer:
        sent = json.dumps(body).encode() if body is not None else b""
        head = f"{method} {path} HTTP/1.1\r\nHost: blurt\r\nContent-Length: {len(sent)}\r\n"
        if sent:
            head += "Content-Type: application/json\r\n"
        if token:
            head += f"Authorization: Bearer {token}\r\n"
        while True:
            used = bool(self._free)
            line = self._free.pop() if used else await asyncio.open_connection(*ADDRESS)
            reader, writer = line
            try:
                writer.write(head.encode() + b"\r\n" + sent)
                top = (await reader.readuntil(b"\r\n\r\n")).decode().lower()
                break
            except (OSError, EOFError):
                # The backend closes a line that nobody used for 5 seconds
                writer.close()
                if not used:
                    raise
        length = next(
            (int(one[15:]) for one in top.split("\r\n") if one.startswith("content-length:")), 0
        )
        answer = await reader.readexactly(length)
        self._free.append(line)
        return int(top.split()[1]), answer


def work_done(process: int) -> float:
    """Seconds that the processor worked for the backend."""
    with open(f"/proc/{process}/stat") as file:
        fields = file.read().rpartition(")")[2].split()
    return (int(fields[11]) + int(fields[12])) / TICKS


async def post(phones: Phones, token: str, text: str) -> str:
    body = {"client_id": uuid4().hex, "book": {"title": "Godan"}, "text": text}
    status, answer = await phones.ask("POST", "/v1/blurts", token, body)
    assert status == 201, answer
    found: str = json.loads(answer)["id"]
    return found


async def measure(phones: Phones, tokens: list[str], process: int, people: int) -> None:
    """Everyone asks what is new, one after the other and evenly over the seconds."""
    waited: list[float] = []
    sizes: list[int] = []
    problems: Counter[str] = Counter()
    _, answer = await phones.ask("GET", "/v1/blurts", tokens[0])
    first = json.loads(answer)
    newest = dict.fromkeys(range(people), first["newest"])
    ids = [blurt["id"] for blurt in first["blurts"]]

    async def look(who: int) -> None:
        began = perf_counter()
        try:
            path = f"/v1/blurts?after={newest[who]}"
            status, answer = await phones.ask("GET", path, tokens[who % len(tokens)])
        except (OSError, EOFError) as error:
            problems[type(error).__name__] += 1
            return
        waited.append(perf_counter() - began)
        sizes.append(len(answer))
        if status == 200:
            newest[who] = json.loads(answer)["newest"]
        else:
            problems[str(status)] += 1

    each_second = people // ASK_EVERY
    asked = each_second * SECONDS
    working = work_done(process)
    began = perf_counter()
    tasks = []
    for number in range(asked):
        await asyncio.sleep(max(0, began + number / each_second - perf_counter()))
        tasks.append(asyncio.create_task(look(number % people)))
        if number % each_second < POSTS:
            tasks.append(
                asyncio.create_task(_quietly(post(phones, tokens[number % WRITERS], "New")))
            )
        if number % each_second < FELT:
            token = tokens[-1 - number % WRITERS]
            path = f"/v1/blurts/{ids[number % len(ids)]}/felt"
            tasks.append(asyncio.create_task(_quietly(phones.ask("POST", path, token))))
    await asyncio.gather(*tasks)
    took = perf_counter() - began
    working = work_done(process) - working
    waited.sort()
    middle, slow = (waited[int(len(waited) * part)] * 1000 for part in (0.5, 0.95))
    print(
        f"{people:>6} people  {each_second:>4} a second  half within {middle:>6.0f} ms"
        f"  most within {slow:>6.0f} ms  processor {working / took:>4.0%}"
        f"  {working / asked * 1000:>5.2f} ms of work each"
        f"  {sum(sizes) / len(sizes) / 1000:>5.1f} KB"
        f"  {dict(problems) or ''}",
        flush=True,
    )


async def _quietly(doing: Awaitable[object]) -> None:
    """A post or a felt that comes too late does not matter here."""
    with suppress(AssertionError, OSError, EOFError):
        await doing


async def run(process: int) -> None:
    phones = Phones()
    for _ in range(100):
        try:
            await phones.ask("GET", "/health")
            break
        except OSError:
            # It is still starting
            await asyncio.sleep(0.2)
    tokens = []
    for _ in range(WRITERS * 3):
        _, answer = await phones.ask("POST", "/v1/readers")
        tokens.append(json.loads(answer)["token"])
    for number in range(BLURTS):
        await post(phones, tokens[number % WRITERS], f"Thought number {number}, " + "अ" * 80)
    print(f"The window has {BLURTS} blurts. Each person asks every {ASK_EVERY} seconds.")
    for people in PEOPLE:
        await measure(phones, tokens, process, people)


def main() -> None:
    # Everyone here has the same address
    many = "100000000"
    limits = {"REQUESTS_PER_MINUTE_PER_ADDRESS": many, "DAILY_GUESTS_PER_ADDRESS": many}
    command = [sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(ADDRESS[1])]
    quiet = subprocess.DEVNULL
    backend = subprocess.Popen(command, env=os.environ | limits, stdout=quiet, stderr=quiet)
    try:
        asyncio.run(run(backend.pid))
    finally:
        backend.terminate()
        backend.wait()


if __name__ == "__main__":
    main()
