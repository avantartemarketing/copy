"""The fake Notion holds the three fixture releases and records every write, so later tests can
assert what would have reached the live plan."""
from v2.fakes import FakeNotion

PERRY = "231e6526-5ca2-8092-ace7-db8733a95f55"


def test_fixtures_load():
    n = FakeNotion()
    names = sorted(c["name"] for c in n.list_campaigns())
    assert names == ["Glenn Ligon - Stranger", "Grayson Perry - The Changeling TL 2026", "Salvador Dali Estate - TBC"]
    assert len(n.plan_rows(PERRY)) == 82


def test_fresh_plan_has_no_copy():
    n = FakeNotion(fresh=True)
    assert not any(r["copy"] for r in n.plan_rows(PERRY))


def test_writes_are_kept_and_rows_change():
    n = FakeNotion(fresh=True)
    row = n.plan_rows(PERRY)[0]
    out = n.write_rows([{"id": row["id"], "text": " Hello \n"}, {"id": "nope", "text": "x"}])
    assert out["written"] == [row["id"]] and out["failed"][0]["id"] == "nope"
    assert n.writes == [(row["id"], "Hello")]
    assert n.plan_rows(PERRY)[0]["copy"] == "Hello"


def test_reads_hand_back_copies():
    n = FakeNotion()
    n.plan_rows(PERRY)[0]["copy"] = "changed by a caller"
    assert n.plan_rows(PERRY)[0]["copy"] != "changed by a caller"
