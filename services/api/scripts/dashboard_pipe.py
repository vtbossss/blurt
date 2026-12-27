"""Shows the live dashboard to someone who may only look after the web app.

Their login cannot open a tunnel. So each connection of the browser goes through the side door as a
command of its own, and the door passes it on to the dashboard and to nothing else. `make dashboard
on=live` runs this, on a laptop, with any Python 3.9 or newer.
"""

import asyncio
import contextlib
import signal
import subprocess
import sys
import tempfile
from pathlib import Path


async def copy(source: asyncio.StreamReader, target: asyncio.StreamWriter) -> None:
    with contextlib.suppress(ConnectionError):
        while data := await source.read(65536):
            target.write(data)
            await target.drain()
    with contextlib.suppress(ConnectionError, OSError):
        target.write_eof()


async def main(port: int, server: str) -> None:
    with tempfile.TemporaryDirectory(prefix="blurt-") as folder:
        # One real login, which the connections share, so each of them starts fast
        shared = ["-o", f"ControlPath={Path(folder) / 'ssh'}"]
        login = await asyncio.create_subprocess_exec(
            "ssh", *shared, "-o", "ControlMaster=yes", "-o", "ConnectTimeout=15", "-N", server
        )

        async def pass_on(browser: asyncio.StreamReader, answer: asyncio.StreamWriter) -> None:
            door = await asyncio.create_subprocess_exec(
                "ssh",
                *shared,
                server,
                "dashboard",
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
            assert door.stdin and door.stdout
            up = asyncio.create_task(copy(browser, door.stdin))
            await copy(door.stdout, answer)
            up.cancel()
            answer.close()
            if door.returncode is None:
                door.terminate()
            await door.wait()

        me = asyncio.current_task()
        assert me
        # So that closing the window also ends the login
        for closing in (signal.SIGTERM, signal.SIGHUP):
            asyncio.get_running_loop().add_signal_handler(closing, me.cancel)
        try:
            await asyncio.start_server(pass_on, "127.0.0.1", port)
            await login.wait()
        finally:
            if login.returncode is None:
                login.terminate()
                await login.wait()


if __name__ == "__main__":
    with contextlib.suppress(KeyboardInterrupt, asyncio.CancelledError):
        asyncio.run(main(int(sys.argv[1]), sys.argv[2]))
