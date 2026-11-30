"""notion.py's changes for V2, on a fake Notion API: a retry when Notion asks for one, V1's campaign
list without V2's property, and V2's own text property read and written whole without touching
V1's draft marks."""
import json

import pytest

import notion

PLAN, CAMPS = "plan-db", "camps-db"


class Res:
    def __init__(self, status, body=None, headers=None):
        self.status_code, self._body, self.headers = status, body or {}, headers or {}
        self.text = json.dumps(self._body)

    def json(self):
        return self._body


class FakeAPI:
    """Notion's API as notion.py calls it, with the campaigns database holding V2's property or not."""

    def __init__(self, with_v2=True, throttle=0):
        self.calls, self.throttle, self.pages = [], throttle, {}
        props = {"Name": {"id": "title", "type": "title"}, "Copy generator": {"id": "v1", "type": "rich_text"},
                 "Launch date": {"id": "ld", "type": "date"}}
        if with_v2:
            props["Copy generator V2"] = {"id": "v2", "type": "rich_text"}
        self.camps = {"object": "database", "properties": props}

    def __call__(self, method, url, headers=None, timeout=None, **kw):
        path = url.replace(notion.API, "")
        self.calls.append((method, path, kw))
        if self.throttle:
            self.throttle -= 1
            return Res(429, {"message": "rate limited"}, {"Retry-After": "0.5"})
        if path == f"/databases/{PLAN}":
            return Res(200, {"properties": {"Campaign": {"name": "Campaign", "type": "relation", "relation": {"database_id": CAMPS}}}})
        if path == f"/databases/{CAMPS}":
            return Res(200, self.camps)
        if path == f"/databases/{CAMPS}/query":
            return Res(200, {"results": []})
        if method == "PATCH" and path.startswith("/pages/"):
            self.pages[path] = kw["json"]
            return Res(200, {})
        if method == "GET" and path.startswith("/pages/p1/properties/v2"):
            if "start_cursor=2" in path:
                return Res(200, {"results": [{"rich_text": {"plain_text": "world"}}], "has_more": False})
            return Res(200, {"results": [{"rich_text": {"plain_text": "hello "}}], "has_more": True, "next_cursor": "2"})
        return Res(404, {"message": "no such path"})


@pytest.fixture()
def api(monkeypatch):
    monkeypatch.setenv("NOTION_TOKEN", "test")
    monkeypatch.setenv("NOTION_DATABASE_ID", PLAN)
    monkeypatch.setattr(notion, "_DB", {"at": 0.0, "db": None})
    monkeypatch.setattr(notion, "_CDB", {"at": 0.0, "id": None, "db": None})
    monkeypatch.setattr(notion, "_CAMPS", {"at": 0.0, "list": None, "lock": notion.threading.Lock(), "refreshing": False})
    slept = []
    monkeypatch.setattr(notion.time, "sleep", slept.append)
    fake = FakeAPI()
    monkeypatch.setattr(notion.requests, "request", fake)
    fake.slept = slept
    return fake


def test_a_rate_limited_call_is_tried_again_after_the_wait_notion_asks_for(api):
    api.throttle = 2
    notion.campaigns(force=True)
    assert api.slept == [0.5, 0.5]


def test_rate_limiting_that_never_ends_is_an_error(api):
    api.throttle = 99
    with pytest.raises(notion.NotionError, match="429"):
        notion.database()
    assert len(api.calls) == notion.RETRIES + 1


def test_v1s_campaign_list_leaves_out_v2s_property(api):
    notion.campaigns(force=True)
    query = next(kw for m, p, kw in api.calls if p.endswith("/query"))
    ids = [v for k, v in query["params"]]
    assert "v2" not in ids and {"title", "v1", "ld"} <= set(ids)


def test_without_v2s_property_v1s_query_is_as_it_was(api, monkeypatch):
    fake = FakeAPI(with_v2=False)
    monkeypatch.setattr(notion.requests, "request", fake)
    notion.campaigns(force=True)
    assert next(kw for m, p, kw in fake.calls if p.endswith("/query"))["params"] is None


def test_v2s_text_is_read_whole_and_written_without_v1s_draft_mark(api):
    assert notion.read_text("p1", "Copy generator V2") == "hello world"
    notion._CAMPS["list"] = [{"id": "p1", "has_draft": False, "saved_at": None}]
    notion.write_text("p1", "Copy generator V2", "x" * 4500)
    body = api.pages["/pages/p1"]["properties"]["Copy generator V2"]["rich_text"]
    assert [len(b["text"]["content"]) for b in body] == [2000, 2000, 500]
    assert notion._CAMPS["list"][0]["has_draft"] is False


def test_too_much_text_is_refused_before_anything_is_written(api):
    with pytest.raises(notion.NotionError, match="100 at most"):
        notion.write_text("p1", "Copy generator V2", "x" * 200_001)
    assert not api.pages


def test_a_missing_property_says_what_to_add(api):
    with pytest.raises(notion.NotionError, match="Add one in Notion"):
        notion.read_text("p1", "Nope")
