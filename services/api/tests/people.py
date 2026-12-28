"""People who use Blurt together, for the tests of friends and circles."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any
from uuid import uuid4

import httpx2
from fastapi.testclient import TestClient
from sqlalchemy import Row, create_engine, text

from app.core.settings import load_settings

GODAN = {"title": "Godan", "author": "Premchand", "catalogue_id": "/works/OL26112603W"}


def run(query: str, **values: object) -> list[Row[Any]]:
    engine = create_engine(load_settings().sqlalchemy_url)
    with engine.begin() as connection:
        result = connection.execute(text(query), values)
        rows = list(result) if result.returns_rows else []
    engine.dispose()
    return rows


@dataclass
class Person:
    client: TestClient
    id: str
    headers: dict[str, str]

    def ask(self, method: str, path: str, **body: object) -> httpx2.Response:
        return self.client.request(method, f"/v1{path}", headers=self.headers, json=body or None)

    def invite(self, circle_id: str | None = None) -> str:
        about = {"circle_id": circle_id} if circle_id else {}
        response = self.ask("POST", "/invites", **about)
        assert response.status_code == 201, response.text
        code: str = response.json()["code"]
        return code

    def accept(self, code: str) -> httpx2.Response:
        return self.ask("POST", "/invites/accept", code=code)

    def friends(self) -> list[Any]:
        response = self.ask("GET", "/friends")
        assert response.status_code == 200
        found: list[Any] = response.json()
        return found

    def read(self, book: dict[str, str] = GODAN, words: str = "He lied to her.") -> Any:
        """Talk about a book, with the free fake Sarvam."""
        saved = self.ask("POST", "/books", **book).json()
        response = self.client.post(
            f"/v1/books/{saved['id']}/entries",
            headers=self.headers,
            data={"text": words, "client_id": str(uuid4()), "chapter": "Secret chapter"},
        )
        assert response.status_code == 201
        return response.json()


def new_person(client: TestClient, name: str) -> Person:
    new = client.post("/v1/readers").json()
    someone = Person(client, new["reader_id"], {"Authorization": f"Bearer {new['token']}"})
    if name:
        someone.ask("PATCH", "/me/profile", name=name)
    return someone


type People = Callable[[str], Person]


def make_friends(one: Person, other: Person) -> None:
    assert other.accept(one.invite()).status_code == 200


def error(response: httpx2.Response) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["code"]
