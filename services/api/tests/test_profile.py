"""What readers say about themselves on their own page."""

from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.main import app

pytestmark = pytest.mark.usefixtures("tables")

EMPTY = {"name": "", "line": "", "card_colours": None, "card_picture": "books"}
HANA = {
    "name": "Hana",
    "line": "Slow, and only at night",
    "card_colours": "monsoon",
    "card_picture": "letter",
}


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


def new_reader(client: TestClient) -> dict[str, str]:
    return {"Authorization": f"Bearer {client.post('/v1/readers').json()['token']}"}


@pytest.fixture
def reader(client: TestClient) -> dict[str, str]:
    return new_reader(client)


def change(client: TestClient, reader: dict[str, str], body: object, status: int = 200) -> Any:
    response = client.patch("/v1/me/profile", headers=reader, json=body)
    assert response.status_code == status, response.text
    return response.json()


def profile(client: TestClient, reader: dict[str, str]) -> Any:
    response = client.get("/v1/me/profile", headers=reader)
    assert response.status_code == 200
    return response.json()


def test_everyone_starts_without_a_name(client: TestClient, reader: dict[str, str]) -> None:
    assert profile(client, reader) == EMPTY


def test_it_can_all_be_saved_at_once(client: TestClient, reader: dict[str, str]) -> None:
    assert change(client, reader, HANA) == HANA
    assert profile(client, reader) == HANA


@pytest.mark.parametrize(
    "body",
    [
        {"name": "Asha"},
        {"line": ""},
        {"card_colours": None},
        {"card_picture": "books"},
        {"name": "", "line": ""},
        {},
    ],
)
def test_a_field_left_out_stays_as_it_was(
    client: TestClient, reader: dict[str, str], body: dict[str, Any]
) -> None:
    change(client, reader, HANA)

    assert change(client, reader, body) == HANA | body
    assert profile(client, reader) == HANA | body


def test_the_first_change_leaves_the_rest_empty(client: TestClient, reader: dict[str, str]) -> None:
    assert change(client, reader, {}) == EMPTY
    assert change(client, reader, {"line": "At night"}) == EMPTY | {"line": "At night"}


def test_text_is_tidied(client: TestClient, reader: dict[str, str]) -> None:
    saved = change(client, reader, {"name": "  Hana\u0000 ", "line": " Slow,\n and  at night "})

    assert (saved["name"], saved["line"]) == ("Hana", "Slow, and at night")


@pytest.mark.parametrize("letter", ["x", "अ", "ஆ", "ଅ", "😀"])
def test_letters_are_counted_and_not_bytes(
    client: TestClient, reader: dict[str, str], letter: str
) -> None:
    longest = {"name": letter * 40, "line": letter * 120}

    saved = change(client, reader, {"name": f"  {letter * 40} ", "line": longest["line"]})

    assert saved == EMPTY | longest


@pytest.mark.parametrize("name", ["हाना", "ஆஷா", "ଆଶା", "ക്രിസ്റ്റഫർ", "नूर‌जहाँ"])
def test_names_in_our_languages_keep_every_letter(
    client: TestClient, reader: dict[str, str], name: str
) -> None:
    change(client, reader, {"name": name})

    assert profile(client, reader)["name"] == name


@pytest.mark.parametrize(
    ("body", "wrong"),
    [
        ({"name": "x" * 41}, "name"),
        ({"line": "x" * 121}, "line"),
        ({"name": None}, "name"),
        ({"card_colours": "pink"}, "card_colours"),
        ({"card_picture": None}, "card_picture"),
        ({"card_picture": "cat"}, "card_picture"),
        # One good value does not save the other
        ({"name": "Asha", "line": "x" * 121}, "line"),
    ],
)
def test_a_wrong_value_changes_nothing(
    client: TestClient, reader: dict[str, str], body: dict[str, Any], wrong: str
) -> None:
    change(client, reader, HANA)

    refused = change(client, reader, body, status=422)

    # The whole answer, so it never repeats what they wrote
    assert refused == {
        "error": {
            "code": "invalid_input",
            "message": f"Something is missing or wrong: {wrong}.",
            "retry": False,
        }
    }
    assert profile(client, reader) == HANA


def test_two_changes_at_the_same_moment_both_count(
    client: TestClient, reader: dict[str, str]
) -> None:
    bodies = [{"name": "Hana"}, {"line": "At night"}, {"card_picture": "letter"}] * 3

    with ThreadPoolExecutor(9) as pool:
        answers = list(pool.map(lambda body: change(client, reader, body), bodies))

    assert len(answers) == 9
    assert profile(client, reader) == EMPTY | {
        "name": "Hana",
        "line": "At night",
        "card_picture": "letter",
    }


def test_nobody_else_sees_it(client: TestClient, reader: dict[str, str]) -> None:
    change(client, reader, HANA)

    assert profile(client, new_reader(client)) == EMPTY


@pytest.mark.parametrize("method", ["GET", "PATCH"])
def test_it_needs_a_token(client: TestClient, method: str) -> None:
    body = {"name": "Hana"} if method == "PATCH" else None

    assert client.request(method, "/v1/me/profile", json=body).status_code == 401


def test_the_settings_do_not_show_it(client: TestClient, reader: dict[str, str]) -> None:
    change(client, reader, HANA)

    assert client.get("/v1/me", headers=reader).json() == {
        "language": None,
        "script": None,
        "voice": None,
    }
