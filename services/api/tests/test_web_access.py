import pytest
from fastapi.testclient import TestClient

from app.core.settings import Settings
from app.main import app

WEB_APP = "http://localhost:8081"
STRANGER = "https://example.com"

pytestmark = pytest.mark.usefixtures("tables")


def ask_first(client: TestClient, origin: str, method: str = "POST") -> dict[str, str]:
    """What a browser sends before the real request. Returns the headers it gets back."""
    response = client.options(
        "/v1/books",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": method,
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    return dict(response.headers)


@pytest.mark.parametrize("method", ["GET", "POST", "PATCH", "DELETE"])
def test_the_web_app_may_call_us_with_a_token(method: str) -> None:
    with TestClient(app) as client:
        headers = ask_first(client, WEB_APP, method)

    assert headers["access-control-allow-origin"] == WEB_APP
    assert method in headers["access-control-allow-methods"]
    assert "Authorization" in headers["access-control-allow-headers"]


def test_the_web_app_can_read_answers_and_errors() -> None:
    with TestClient(app, headers={"Origin": WEB_APP}) as client:
        responses = [
            client.get("/health"),
            client.post("/v1/readers"),
            client.post("/v1/books"),
            client.get("/nowhere"),
        ]

    assert [response.status_code for response in responses] == [200, 201, 401, 404]
    for response in responses:
        assert response.headers["access-control-allow-origin"] == WEB_APP


def test_other_websites_are_not_allowed() -> None:
    with TestClient(app) as client:
        assert "access-control-allow-origin" not in ask_first(client, STRANGER)
        answer = client.get("/health", headers={"Origin": STRANGER})

    assert "access-control-allow-origin" not in answer.headers


def test_no_website_is_allowed_unless_we_say_so(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("WEB_ORIGINS")

    assert Settings().allowed_origins == []


def test_several_addresses_can_be_allowed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WEB_ORIGINS", " https://blurt.example/, http://localhost:8081 ,")

    assert Settings().allowed_origins == ["https://blurt.example", "http://localhost:8081"]


def test_the_docs_page_works_behind_the_live_proxy() -> None:
    """People open /api/docs, and the proxy asks us for /docs."""
    with TestClient(app, root_path="/api") as client:
        page = client.get("/docs")
        description = client.get("/openapi.json")
        new_reader = client.post("/v1/readers")

    assert "'/api/openapi.json'" in page.text
    # So "Try it out" sends its requests to the right place too
    assert description.json()["servers"] == [{"url": "/api"}]
    assert new_reader.status_code == 201
