"""A reader deletes everything. Nothing about them may stay."""

import asyncio
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from threading import Event
from typing import Any
from uuid import UUID

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Row, create_engine, text

from app.clients.mail import FAKE_CODE
from app.clients.sarvam import Transcript
from app.core.settings import load_settings
from app.main import app
from app.repositories.tables import Base
from app.services.limits import BlurtLimits, CodeLimits
from tests.sounds import recording
from tests.speaking import create_sarvam, speak

pytestmark = pytest.mark.usefixtures("tables")

# These never say who
NOBODYS = {
    *("recap_feedback", "feedback", "server_checks", "circles", "catalogue", "refreshes"),
    "book_ideas",
}


@dataclass
class Guest:
    id: str
    headers: dict[str, str]


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


def run(query: str, **values: object) -> list[Row[Any]]:
    engine = create_engine(load_settings().sqlalchemy_url)
    with engine.begin() as connection:
        result = connection.execute(text(query), values)
        rows = list(result) if result.returns_rows else []
    engine.dispose()
    return rows


def new_guest(client: TestClient) -> Guest:
    new = client.post("/v1/readers").json()
    return Guest(new["reader_id"], {"Authorization": f"Bearer {new['token']}"})


def log_in(client: TestClient, guest: Guest) -> None:
    """With an email of their own."""
    app.state.code_limits = CodeLimits(
        each_email=1, each_device=1, each_address=1, everyone=1, seconds_between=0
    )
    login = {"email": f"{guest.id}@example.com"}
    client.post("/v1/me/login/code", headers=guest.headers, json=login)
    logged_in = client.post("/v1/me/login", headers=guest.headers, json=login | {"code": FAKE_CODE})
    assert logged_in.status_code == 200


def fill_a_journal(client: TestClient, guest: Guest, *, logs_in: bool = True) -> list[str]:
    """Use every part of Blurt once, with the free fake. Returns the IDs of what was saved."""
    client.patch("/v1/me", headers=guest.headers, json={"language": "hi-IN"})
    entry = speak(client, recording(), guest.headers).json()
    recaps = [
        client.post(
            f"/v1/books/{entry['book_id']}/recaps", headers=guest.headers, json={"scope": scope}
        ).json()
        for scope in ("recent", "whole_book")
    ]
    client.patch("/v1/me/profile", headers=guest.headers, json={"name": "Hana"})
    if logs_in:
        log_in(client, guest)
    pins = [
        client.post(
            "/v1/pins", headers=guest.headers, json={"client_id": "a", "text": "A wish."} | about
        ).json()
        for about in ({"client_id": "typed"}, {"entry_id": entry["id"]})
    ]
    other = new_guest(client)
    client.patch("/v1/me/profile", headers=other.headers, json={"name": "Asha"})
    for one, two in ((guest, other), (other, guest)):
        invite = client.post("/v1/invites", headers=one.headers).json()
        client.post("/v1/invites/accept", headers=two.headers, json={"code": invite["code"]})
        # Not friends for a moment, so that the second invite is used too
        if one is guest:
            client.delete(f"/v1/friends/{other.id}", headers=guest.headers)
    circle = client.post(
        "/v1/circles",
        headers=guest.headers,
        json={"book": {"title": "A book", "author": "Someone"}, "member_ids": [other.id]},
    ).json()
    thought = (entry["takeaways"] or [entry["transcript_shown"]])[0]
    shared = client.post(
        f"/v1/circles/{circle['id']}/thoughts",
        headers=guest.headers,
        json={"thoughts": [{"entry_id": entry["id"], "text": thought}]},
    )
    assert shared.status_code == 200
    for one in (guest, other):
        blurt = client.post(
            "/v1/blurts",
            headers=one.headers,
            json={"client_id": "a", "book": {"title": "A book"}, "text": "I loved it."},
        )
        assert blurt.status_code == 201
    # The other one's
    about = f"/v1/blurts/{blurt.json()['id']}"
    assert client.post(f"{about}/hide-person", headers=guest.headers).status_code == 200
    assert client.post(f"{about}/felt", headers=guest.headers).status_code == 204
    app.state.blurt_limits = BlurtLimits()
    report = client.post(f"{about}/reports", headers=guest.headers, json={"reason": "rude"})
    assert report.status_code == 204
    for table, amount in (
        ("speech_use", "seconds"),
        ("recap_use", "recaps"),
        ("photo_use", "photos"),
    ):
        # The fake is not counted, so add what the real Sarvam would
        run(f"INSERT INTO {table} (day, who, {amount}) VALUES (now(), :who, 1)", who=guest.id)
    return [guest.id, entry["book_id"], entry["id"], *(saved["id"] for saved in recaps + pins)]


def tables_with(name: str) -> set[str]:
    """Every table with this ID anywhere in a row. It covers new tables by itself."""
    return {
        table
        for table in Base.metadata.tables
        if run(f"SELECT 1 FROM {table} WHERE {table}::text LIKE :name LIMIT 1", name=f"%{name}%")
    }


def test_nothing_about_them_stays(client: TestClient) -> None:
    guest = new_guest(client)
    saved = fill_a_journal(client, guest)
    # Without this, the test could pass because it looked in the wrong place
    assert set.union(*map(tables_with, saved)) == Base.metadata.tables.keys() - NOBODYS

    response = client.delete("/v1/me", headers=guest.headers)

    assert response.status_code == 204
    assert response.content == b""
    assert [tables_with(name) for name in saved] == [set()] * len(saved)


def test_the_token_stops_working(client: TestClient) -> None:
    guest = new_guest(client)
    client.delete("/v1/me", headers=guest.headers)

    for response in (
        client.get("/v1/me", headers=guest.headers),
        client.get("/v1/books", headers=guest.headers),
        client.delete("/v1/me", headers=guest.headers),
    ):
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "unauthorized"


def test_other_readers_keep_everything(client: TestClient) -> None:
    guest, other = new_guest(client), new_guest(client)
    fill_a_journal(client, guest)
    saved = fill_a_journal(client, other)
    before = [tables_with(name) for name in saved]
    app.state.recordings.heard(UUID(other.id), b"a")[0] = Transcript("words", "en-IN")

    client.delete("/v1/me", headers=guest.headers)

    assert [tables_with(name) for name in saved] == before
    assert app.state.recordings.heard(UUID(other.id), b"a") != {}
    assert client.get("/v1/me", headers=other.headers).json()["language"] == "hi-IN"


def test_words_we_only_remember_go_too(client: TestClient) -> None:
    """After a try that failed, the text of the parts that worked is in memory for a day."""
    guest = new_guest(client)
    app.state.recordings.heard(UUID(guest.id), b"a")[0] = Transcript("words", "en-IN")

    client.delete("/v1/me", headers=guest.headers)

    assert app.state.recordings.heard(UUID(guest.id), b"a") == {}


def test_their_blurts_go_from_everyones_window(client: TestClient) -> None:
    guest, other = new_guest(client), new_guest(client)
    fill_a_journal(client, guest)
    before = client.get("/v1/blurts", headers=other.headers).json()
    # The newest one is the last that this wrote, for the other guest
    blurt = before["blurts"][1]

    client.delete("/v1/me", headers=guest.headers)

    after = client.get(f"/v1/blurts?after={before['newest']}", headers=other.headers).json()
    assert blurt["id"] in after["gone"]
    shown = client.get("/v1/blurts", headers=other.headers).json()["blurts"]
    assert blurt["id"] not in [one["id"] for one in shown]


def test_a_recording_on_its_way_is_not_saved(client: TestClient) -> None:
    guest = new_guest(client)
    listening, deleted = Event(), Event()

    async def answer(_: httpx2.Request) -> httpx2.Response:
        listening.set()
        await asyncio.to_thread(deleted.wait, 10)
        return httpx2.Response(200, json={"transcript": "too late", "language_code": "en-IN"})

    app.state.sarvam = create_sarvam(answer)
    run("DELETE FROM sarvam_calls")
    audio = recording()
    with ThreadPoolExecutor(1) as pool:
        speaking = pool.submit(speak, client, audio, guest.headers)
        try:
            assert listening.wait(10)
            assert client.delete("/v1/me", headers=guest.headers).status_code == 204
        finally:
            deleted.set()
        response = speaking.result()

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"
    assert tables_with(guest.id) == tables_with("too late") == set()
    assert app.state.recordings.heard(UUID(guest.id), audio) == {}
    # We paid for it, so it still counts as spending
    [speech] = run("SELECT * FROM sarvam_calls WHERE job = 'speech'")
    assert (speech.reader_id, speech.result) == (None, "ok")
