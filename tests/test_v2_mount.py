"""V2 is mounted beside V1: its page and assets are served at /v2, behind V1's gate, and the health
check says what V2 runs on without giving any secret away."""
import os

import pytest


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.delenv("CLAUDE_MODEL_V2", raising=False)
    import app as app_module
    return app_module.app.test_client()


def test_v2_page_is_served_at_every_address(client):
    for path in ("/v2", "/v2/", "/v2/c/abc", "/v2/c/abc/grayson-perry", "/v2/learned", "/v2/rules"):
        r = client.get(path)
        assert r.status_code == 200, path
        assert b"Copy Generator V2" in r.data


def test_v1_is_still_at_the_root(client):
    r = client.get("/")
    assert r.status_code == 200
    assert b"Copy Generator" in r.data


def test_assets_stay_inside_tool_v2(client):
    assert client.get("/v2/assets/index.html").status_code == 200
    assert client.get("/v2/assets/../app.py").status_code == 404
    assert client.get("/v2/assets/..%2Fapp.py").status_code == 404


def test_health_reports_v2_settings(client):
    v2 = client.get("/api/health").get_json()["v2"]
    assert v2["model"] == "claude-opus-5-5"
    assert v2["state_property"] == "Copy generator V2"
    assert v2["mode"] in ("live", "dry-run", "fake")
    assert not any("key" in k.lower() or "token" in k.lower() for k in v2)
