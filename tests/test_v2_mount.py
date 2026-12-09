"""V2 is the standard version: its page is served at / and its assets at /v2/assets, behind the gate in
app.py; the addresses it had under /v2 are sent on; V1 is kept at /v1; and the health check says what
V2 runs on without giving any secret away."""
import os

import pytest


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.delenv("CLAUDE_MODEL_V2", raising=False)
    import app as app_module
    return app_module.app.test_client()


def test_v2_page_is_served_at_every_address(client):
    for path in ("/", "/c/abc", "/c/abc/grayson-perry", "/learned", "/rules"):
        r = client.get(path)
        assert r.status_code == 200, path
        assert b"/v2/assets/app.js" in r.data, path
        assert b"<title>Copy Generator</title>" in r.data, path


def test_an_address_from_when_v2_was_at_v2_is_sent_on(client):
    for old, new in (("/v2", "/"), ("/v2/", "/"), ("/v2/c/abc", "/c/abc"), ("/v2/c/abc/grayson-perry", "/c/abc/grayson-perry"),
                     ("/v2/learned", "/learned"), ("/v2/rules", "/rules"), ("/v2/c/abc?x=1", "/c/abc?x=1")):
        r = client.get(old)
        assert r.status_code == 302, old
        assert r.headers["Location"] == new, old
    assert client.get("/v2//evil.example").headers["Location"] == "http://localhost/v2/evil.example"   # never another host


def test_v1_is_kept_at_v1(client):
    for path in ("/v1", "/v1/", "/v1/c/abc", "/v1/c/abc/grayson-perry"):
        r = client.get(path)
        assert r.status_code == 200, path
        assert b"/api/notion/campaigns" in r.data and b"/v2/assets" not in r.data, path


def test_signed_out_a_page_goes_to_sign_in_and_comes_back(client, monkeypatch):
    import app as app_module
    monkeypatch.setattr(app_module, "GOOGLE_ID", "an-id")
    assert client.get("/c/abc").headers["Location"] == "/login?next=%2Fc%2Fabc"
    assert client.get("/v1/c/abc").headers["Location"] == "/login?next=%2Fv1%2Fc%2Fabc"
    assert client.get("/api/v2/campaigns").status_code == 401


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
