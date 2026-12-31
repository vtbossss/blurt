"""The live server deletes old versions after a deploy. These run its real script, with a made-up
`docker` that only writes down what it should delete."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "deploy" / "server.sh"
# Knows the images in a file, with one "time ID tag" on each line
DOCKER = """#!/usr/bin/env bash
here=$(dirname "$0")
case "$*" in
  "compose "*" ps "*) [ ! -s "$here/running" ] || echo container ;;
  "inspect "*) cat "$here/running" ;;
  "image ls "*) cut -d' ' -f3 "$here/images" ;;
  "image inspect "*) grep " ${5##*:}$" "$here/images" ;;
  "image rm "*) [ "$3" != "$(cat "$here/stuck" 2> /dev/null)" ] && echo "$3" >> "$here/deleted" ;;
  *) echo "Not expected: $*" >> "$here/deleted" ;;
esac
"""


class Server:
    def __init__(self, folder: Path) -> None:
        self.docker = folder / "bin"
        self.git = folder / ".git"
        self.script = folder / "services" / "api" / "deploy" / "server.sh"
        for made in (self.docker, self.git, self.script.parent):
            made.mkdir(parents=True)
        shutil.copy(SCRIPT, self.script)
        (self.docker / "docker").write_text(DOCKER)
        (self.docker / "docker").chmod(0o755)

    def delete_old(self, which: str, images: list[str], running: str) -> tuple[int, list[str]]:
        """The exit code, and what it deleted."""
        (self.docker / "images").write_text("".join(f"{image}\n" for image in images))
        (self.docker / "running").write_text(f"blurt-{which}:{running}\n" if running else "")
        path = f"{self.docker}:{os.environ['PATH']}"
        done = subprocess.run(
            ["bash", self.script, "delete-old-versions", which],
            env={"PATH": path, "COMPOSE_PROJECT_NAME": "made-up"},
            check=False,
            capture_output=True,
        )
        deleted = self.docker / "deleted"
        return done.returncode, deleted.read_text().split() if deleted.exists() else []


@pytest.fixture
def server(tmp_path: Path) -> Server:
    return Server(tmp_path)


def versions(*numbers: int) -> list[str]:
    """Not in order, because Docker does not promise one."""
    return [f"2026-12-{n:02}T10:00:00Z sha256:{n} aaaaaa{n}" for n in sorted(numbers, key=str)]


@pytest.mark.parametrize("which", ["api", "web"])
def test_the_last_three_versions_stay(server: Server, which: str) -> None:
    images = versions(1, 2, 3, 4, 5)

    assert server.delete_old(which, images, "aaaaaa5") == (
        0,
        [f"blurt-{which}:aaaaaa2", f"blurt-{which}:aaaaaa1"],
    )


def test_three_or_fewer_all_stay(server: Server) -> None:
    assert server.delete_old("api", versions(1, 2, 3), "aaaaaa3") == (0, [])


def test_the_running_version_and_the_one_to_go_back_to_stay(server: Server) -> None:
    (server.git / "blurt-app-before").write_text("aaaaaa1\n")

    assert server.delete_old("web", versions(1, 2, 3, 4, 5, 6), "aaaaaa2") == (
        0,
        ["blurt-web:aaaaaa3"],
    )


def test_only_names_that_a_deploy_makes_up_are_deleted(server: Server) -> None:
    old = [f"2026-11-01T10:00:00Z sha256:9 {tag}" for tag in ("live", "dev", "prod", "<none>")]

    assert server.delete_old("api", [*old, *versions(1, 2, 3, 4)], "aaaaaa4") == (
        0,
        ["blurt-api:aaaaaa1"],
    )


def test_two_names_of_the_same_image_count_once(server: Server) -> None:
    """A deploy without a change in the code gives the same image a second name."""
    again = "2026-12-04T10:00:00Z sha256:4 bbbbbb4-dirty"

    assert server.delete_old("api", [again, *versions(1, 2, 3, 4)], "aaaaaa4") == (
        0,
        ["blurt-api:aaaaaa1"],
    )


def test_nothing_is_deleted_if_we_do_not_know_what_is_running(server: Server) -> None:
    assert server.delete_old("api", versions(1, 2, 3, 4, 5), "") == (1, [])


def test_one_that_docker_keeps_does_not_stop_the_others(server: Server) -> None:
    (server.docker / "stuck").write_text("blurt-api:aaaaaa2")

    assert server.delete_old("api", versions(1, 2, 3, 4, 5), "aaaaaa5") == (
        0,
        ["blurt-api:aaaaaa1"],
    )
