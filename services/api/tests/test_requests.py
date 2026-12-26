"""The requests that `make api-try` sends."""

import re
from pathlib import Path

from app.main import app

REQUEST = re.compile(r"^([A-Z]+) \{\{address\}\}(\S+)", re.MULTILINE)


def test_every_endpoint_has_a_request_to_try() -> None:
    """If this fails, add the endpoint to a file in services/api/requests."""
    tried = {
        request
        for file in Path("requests").glob("*.hurl")
        for request in REQUEST.findall(file.read_text())
    }
    missing = [
        f"{method.upper()} {path}"
        for path, methods in app.openapi()["paths"].items()
        for method in methods
        # An ID in the address can be anything, such as {{book}}
        if not any(
            tried_method == method.upper()
            and re.fullmatch(re.sub(r"\{\w+\}", r"[^/]+", path), tried_path.partition("?")[0])
            for tried_method, tried_path in tried
        )
    ]
    assert missing == []
