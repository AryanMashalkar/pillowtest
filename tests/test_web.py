"""The web app is served by the API and every file it refers to exists."""

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from pillowtest.api.app import WEB, create_app
from pillowtest.core.config import Settings

FILES = sorted(p for p in WEB.rglob("*") if p.is_file())


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    return TestClient(create_app(Settings(db_path=str(tmp_path / "web.db"))))


def test_home_page_is_served(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert 'id="test-capture"' in response.text


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_every_web_file_is_served(client: TestClient, path: Path) -> None:
    assert client.get(f"/{path.relative_to(WEB).as_posix()}").status_code == 200


def test_local_imports_and_links_exist() -> None:
    # Bare specifiers such as "three" come from the import map, so only "./" imports count.
    pattern = re.compile(
        r"""(?:from ["'](?=\./)|src="|href="|new URL\(")([\w./-]+\.(?:js|css))["']""")
    for path in (p for p in FILES if p.suffix in {".html", ".js", ".css"}):
        for target in pattern.findall(path.read_text(encoding="utf-8")):
            assert (path.parent / target).is_file(), f"{path.name} refers to missing {target}"


def test_static_mount_does_not_hide_api_errors(client: TestClient) -> None:
    response = client.get("/api/v1/nope")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "http_error"


def test_web_code_never_writes_html_strings() -> None:
    """User-entered names must only reach the page as text (the example has none)."""
    for path in (WEB / "js").glob("*.js"):
        assert "innerHTML" not in path.read_text(encoding="utf-8"), path.name
