"""V2's API end to end, in fake mode (no keys, the fixture releases): open Perry's campaign, give the
details and the product page, take a version, edit it, answer the debrief, build the plan, approve
pieces at the exact text seen, and write. A stale revision and a stale text are refused, and only
approved pieces reach Notion."""
import json
import pathlib

import pytest

FIX = pathlib.Path(__file__).parent / "fixtures"
CID = "231e6526-5ca2-8092-ace7-db8733a95f55"
PERRY = json.loads((FIX / "grayson-perry-tl-26" / "state.json").read_text(encoding="utf-8"))


@pytest.fixture()
def api(monkeypatch):
    monkeypatch.setenv("V2_FAKES", "1")
    monkeypatch.delenv("V2_DRY_RUN", raising=False)
    from v2 import backends, routes
    monkeypatch.setattr(backends, "_BACKEND", {"which": None, "it": None})
    monkeypatch.setattr(routes, "_SERVICE", {"mode": None, "it": None})
    import app as app_module
    client = app_module.app.test_client()

    class Api:
        rev = None

        def get(self, path):
            r = client.get(path)
            return r.status_code, r.get_json()

        def act(self, action, args=None, rev=None, expect=200):
            r = client.post(f"/api/v2/c/{CID}/act", json={"rev": self.rev if rev is None else rev, "action": action, "args": args or {}})
            body = r.get_json()
            assert r.status_code == expect, body
            if r.status_code == 200:
                self.rev = body["view"]["rev"]
            return body

        def run(self, action, args=None):
            r = client.post(f"/api/v2/c/{CID}/run", json={"rev": self.rev, "action": action, "args": args or {}})
            events = []
            for block in r.data.decode().split("\n\n"):
                lines = dict(line.split(": ", 1) for line in block.splitlines() if ": " in line and not line.startswith(":"))
                if "event" in lines:
                    events.append((lines["event"], json.loads(lines["data"])))
            kind, last = events[-1]
            assert kind == "done", last
            self.rev = last["view"]["rev"]
            return last, [e for k, e in events if k == "status"]

    a = Api()
    a.client = client
    a.notion = backends.backend()
    return a


def test_the_whole_flow(api):
    status, body = api.get("/api/v2/campaigns")
    assert status == 200 and len(body["campaigns"]) == 3
    status, body = api.get(f"/api/v2/c/{CID}")
    assert body["view"] is None and body["campaign"]["name"].startswith("Grayson Perry")

    r = api.client.post(f"/api/v2/c/{CID}/open")
    v = r.get_json()["view"]
    api.rev = v["rev"]
    assert v["stage"] == "details" and v["facts"]["artist"] == "Grayson Perry"

    api.act("details.set", {"fields": {k: PERRY["facts"][k] for k in ("edition_phrase", "beneficiary", "beneficiary_handle", "link", "handle", "quote", "bio")}})
    v = api.act("details.confirm")["view"]
    assert v["stage"] == "descriptions"
    api.act("pages.set", {"page": PERRY["page"]})

    out, said = api.run("versions.suggest")
    v = out["view"]
    assert v["stage"] == "versions" and [x["label"] for x in v["versions"]] == ["A", "B", "C"] and said

    v = api.act("versions.choose", {"id": "v2"})["view"]
    assert v["stage"] == "email" and v["email"]["hook"] == v["versions"][1]["hook"]
    api.act("email.set", {"parts": {"hook": v["email"]["hook"].replace("drawn by hand", "drawn by Perry's hand")}})
    out, _ = api.run("email.done")
    v = out["view"]
    assert v["stage"] == "debrief" and v["debrief"][0]["part"] == "hook" and v["debrief"][0]["question"]

    out, _ = api.run("debrief.answer", {"i": 0, "reason": "It's his own hand that makes it."})
    assert out["view"]["debrief"][0]["draft"]["text"]
    api.act("lesson.keep", {"i": 0})
    assert len(api.notion.lessons) == 1
    lesson = next(iter(api.notion.lessons.values()))
    assert lesson["reach"] == "artist" and lesson["artist"] == "Grayson Perry" and lesson["release"] == CID
    api.act("debrief.done")

    out, said = api.run("plan.show_all", {"on": True})
    v = out["view"]
    assert v["stage"] == "plan" and v["counts"] == {"pieces": 28, "approved": 1} and said
    first = v["pieces"][0]
    assert first["status"] == "new" and {s["src"] for s in first["segments"]} <= {"house", "detail", "writer", "agent", "yours"}

    api.act("piece.approve", {"id": first["id"], "hash": "hstale"}, expect=400)
    api.act("piece.approve", {"id": first["id"], "hash": first["hash"]}, rev=api.rev - 1, expect=409)
    for p in v["pieces"][:3]:
        v = api.act("piece.approve", {"id": p["id"], "hash": p["hash"]})["view"]
    assert v["counts"]["approved"] == 4

    tweet = next(p for p in v["pieces"] if p["key"] == "twitter:announce")
    assert tweet["x_len"] <= 280 and tweet["changes"][0]["kind"] == "rewrite" and tweet["target"] == [180, 220, 240]

    api.notion.writes.clear()
    out, _ = api.run("write.go")
    approved_rows = {r["id"] for p in out["view"]["pieces"] if p["status"] == "approved" for r in p["rows"]}
    assert {rid for rid, _ in api.notion.writes} == approved_rows and out["written"] == len(approved_rows)
    assert out["view"]["stage"] == "done"


def test_typing_is_routed_never_acted_on(api):
    r = api.client.post(f"/api/v2/c/{CID}/open")
    api.rev = r.get_json()["view"]["rev"]
    out, _ = api.run("say", {"text": "Make it punchier"})
    assert out["routed"]["kind"] == "refuse" and out["view"]["stage"] == "details"
    assert [t["who"] for t in out["view"]["thread"]] == ["me", "agent"]


def test_a_long_action_that_fails_says_why(api):
    r = api.client.post(f"/api/v2/c/{CID}/open")
    api.rev = r.get_json()["view"]["rev"]
    res = api.client.post(f"/api/v2/c/{CID}/run", json={"rev": api.rev, "action": "versions.suggest", "args": {}})
    assert "event: error" in res.data.decode() and "Paste the product descriptions first" in res.data.decode()
