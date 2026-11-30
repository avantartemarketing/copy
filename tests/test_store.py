"""Where a release's state is kept: saved on every change, refused from a stale window, never
overwritten after a failed read, and never past Notion's limit."""
import json
import threading

import pytest

from v2 import backends
from v2 import lessons as L
from v2.fakes import FakeNotion
from v2.store import Conflict, Store, StoreError, TooBig, size

CID = "231e6526-5ca2-8092-ace7-db8733a95f55"


def store():
    n = FakeNotion(fresh=True)
    return Store(n), n


def test_a_new_release_starts_at_revision_one_and_an_existing_one_wins():
    s, n = store()
    assert s.get(CID) is None
    st = s.create(CID, {"stage": "details"}, "tom@example.com")
    assert st["rev"] == 1 and json.loads(n.states[CID])["savedBy"] == "tom@example.com"
    assert s.create(CID, {"stage": "something else"})["stage"] == "details"


def test_every_change_is_saved_at_once_with_the_next_revision():
    s, n = store()
    s.create(CID, {"stage": "details", "facts": {}})
    st, out = s.change(CID, 1, lambda st: st["facts"].update(artist="Grayson Perry") or "done")
    assert st["rev"] == 2 and out == "done"
    assert json.loads(n.states[CID])["facts"]["artist"] == "Grayson Perry"
    assert sum(1 for c in n.calls if c[0] == "write_state") == 2


def test_an_action_from_an_older_revision_is_refused():
    s, _ = store()
    s.create(CID, {"n": 0})
    s.change(CID, 1, lambda st: st.update(n=1))
    with pytest.raises(Conflict) as e:
        s.change(CID, 1, lambda st: st.update(n=99))
    assert e.value.current == 2 and s.get(CID)["n"] == 1


def test_a_change_that_fails_saves_nothing():
    s, n = store()
    s.create(CID, {"n": 0})
    writes = len(n.calls)

    def boom(st):
        st["n"] = 5
        raise ValueError("no")
    with pytest.raises(ValueError):
        s.change(CID, 1, boom)
    assert s.get(CID)["n"] == 0 and s.get(CID)["rev"] == 1 and len(n.calls) == writes   # the cache answered; nothing written


def test_a_revision_the_cache_doesnt_know_reads_notion_again():
    s, n = store()
    s.create(CID, {"n": 0})
    n.states[CID] = json.dumps({"rev": 7, "n": 7})          # saved elsewhere since
    st, _ = s.change(CID, 7, lambda st: st.update(n=8))
    assert st["rev"] == 8 and st["n"] == 8


def test_a_state_that_fails_to_load_is_never_overwritten():
    s, n = store()
    n.states[CID] = "{not json"
    with pytest.raises(StoreError, match="nothing will be saved over it"):
        s.create(CID, {"stage": "details"})
    assert n.states[CID] == "{not json"

    class Down(FakeNotion):
        def read_state(self, campaign_id):
            raise RuntimeError("Notion 502")
    down = Down(fresh=True)
    with pytest.raises(StoreError, match="could not be read"):
        Store(down).create(CID, {"stage": "details"})
    assert CID not in down.states


def test_notions_limit_is_kept():
    s, _ = store()
    s.create(CID, {"text": ""})
    with pytest.raises(TooBig):
        s.change(CID, 1, lambda st: st.update(text="x" * 201_000))
    assert size({"text": "x" * 4000}) == 3


def test_one_change_at_a_time_per_release():
    s, _ = store()
    s.create(CID, {"n": 0})
    errors, done = [], []

    def bump():
        for _ in range(20):
            while True:
                st = s.get(CID)
                try:
                    s.change(CID, st["rev"], lambda x: x.update(n=x["n"] + 1))
                    done.append(1)
                    break
                except Conflict:
                    continue
                except Exception as e:      # pragma: no cover
                    errors.append(e)
                    return
    threads = [threading.Thread(target=bump) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors and s.get(CID)["n"] == 80 == len(done)


def test_the_dry_run_keeps_every_write_in_memory(monkeypatch):
    calls = []
    monkeypatch.setattr(backends.RealNotion, "read_state", lambda self, cid: calls.append(cid) or None)
    monkeypatch.setattr(backends.RealNotion, "list_lessons", lambda self: [])
    dry = backends.DryRunNotion()
    dry.write_state(CID, '{"rev": 3}')
    assert dry.read_state(CID) == '{"rev": 3}' and calls == []
    assert dry.write_rows([{"id": "r1", "text": " Hi "}]) == {"written": ["r1"], "failed": []}
    saved = dry.save_lesson(L.new("Keep the museum's full name.", artist="Grayson Perry"))
    assert saved["id"].startswith("dry-") and dry.list_lessons() == [saved]


def test_the_backend_follows_the_mode(monkeypatch):
    monkeypatch.setenv("V2_FAKES", "1")
    assert isinstance(backends.backend(), FakeNotion)
    monkeypatch.delenv("V2_FAKES")
    monkeypatch.setenv("V2_DRY_RUN", "1")
    assert isinstance(backends.backend(), backends.DryRunNotion)


def test_a_dry_run_reads_a_missing_v2_property_as_nothing_saved(monkeypatch):
    import notion

    def missing(self, cid):
        raise notion.NotionError("V2 needs a text property called “Copy generator V2” on the campaigns database.")
    monkeypatch.setattr(backends.RealNotion, "read_state", missing)
    dry = backends.DryRunNotion()
    assert dry.read_state(CID) is None
    monkeypatch.setattr(backends.RealNotion, "read_state", lambda self, cid: (_ for _ in ()).throw(notion.NotionError("Notion 502")))
    with pytest.raises(notion.NotionError):
        dry.read_state(CID)
