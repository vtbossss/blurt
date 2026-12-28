"""Books for someone who does not know where to start."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.words import plain_words

pytestmark = pytest.mark.usefixtures("tables")


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        token = test_client.post("/v1/readers").json()["token"]
        test_client.headers["Authorization"] = f"Bearer {token}"
        yield test_client


def test_there_are_20_different_books_with_covers(client: TestClient) -> None:
    books = client.get("/v1/books/popular").json()

    assert len(books) == 20
    assert all(set(book) == {"title", "author", "cover_url", "catalogue_id"} for book in books)
    for different in (
        {book["catalogue_id"] for book in books},
        {book["cover_url"] for book in books},
        {plain_words(book["title"]) for book in books},
    ):
        assert len(different) == 20


def test_each_one_can_be_added_as_it_is(client: TestClient) -> None:
    for book in client.get("/v1/books/popular").json():
        added = client.post("/v1/books", json=book)

        assert added.status_code == 201, added.text
        assert added.json().items() >= book.items()
        assert client.post("/v1/books", json=book).json()["id"] == added.json()["id"]


def test_it_needs_a_token(client: TestClient) -> None:
    response = client.get("/v1/books/popular", headers={"Authorization": ""})

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"
