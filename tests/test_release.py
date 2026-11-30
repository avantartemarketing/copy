"""A release's state through the writer's actions, on Perry with the fake Notion and the fake Claude:
building the plan, approving at the exact text, edits and the second press, what a change to the
details does to approvals, and what Write writes."""
import json
import pathlib

import pytest

from v2 import plan as PL
from v2 import release as RL
from v2.fakes import FakeClaude, FakeNotion
from v2.store import size

FIX = pathlib.Path(__file__).parent / "fixtures"
CID = "231e6526-5ca2-8092-ace7-db8733a95f55"
BRAND = ("Announcing ‘The Changeling’, a new limited edition silkscreen print by Grayson Perry in support of the "
         "Foundling Museum, which reimagines changeling folklore.\n\nLaunches {date} at 14:00 UK time: https://avantarte.co/grayson-perry")
ARTIST = ("Announcing ‘The Changeling’, my new limited edition silkscreen print with Avant Arte in support of the "
          "Foundling Museum, which reimagines changeling folklore.\n\nLaunches {date} at 14:00 UK time: https://avantarte.co/grayson-perry")


def tweets(user):
    date = "1 May" if "launches on 1 May" in user else "30 April"
    return {"tweet": (ARTIST if "the artist's own tweet" in user else BRAND).format(date=date)}


@pytest.fixture()
def perry():
    n = FakeNotion(fresh=True)
    fx = json.loads((FIX / "grayson-perry-tl-26" / "state.json").read_text(encoding="utf-8"))
    st = RL.new_state(n.campaign(CID))
    st["facts"].update(fx["facts"])
    st["page"] = fx["page"]
    st["email"] = {k: v for k, v in fx["blocks"].items()}
    st["email_done"] = {"by": "tom@example.com", "at": "2026-11-30T10:00:00Z"}
    st["show_all"] = True
    claude = FakeClaude(defaults={"rewrite_tweet": tweets})
    proposed, placements = RL.build(st, n.plan_rows(CID), claude, parallel=False)
    return {"n": n, "st": st, "claude": claude, "proposed": proposed, "placements": placements}


def by_key(ctx, key):
    d = next(d for d in ctx["proposed"] if d["key"] == key)
    return RL.piece(ctx["st"], d["id"]), d


def approve_all(ctx, who="tom@example.com"):
    for d in ctx["proposed"]:
        e = RL.piece(ctx["st"], d["id"])
        if e["status"] != "approved":
            RL.approve(ctx["st"], ctx["proposed"], d["id"], PL.hash_text(RL.current(e, d)), who)


def test_a_new_release_starts_from_its_campaign():
    st = RL.new_state(FakeNotion().campaign(CID))
    assert st["stage"] == "details" and st["facts"]["artist"] == "Grayson Perry" and st["facts"]["launch_at"] == "2026-04-30T14:00"


def test_the_plan_is_built_with_the_writers_email_already_approved(perry):
    st = perry["st"]
    assert len(st["pieces"]) == 28
    email, _ = by_key(perry, "email:announce")
    assert email["status"] == "approved" and email["approved"]["with_email"]
    assert sum(p["status"] == "approved" for p in st["pieces"]) == 1
    assert [c["skill"] for c in perry["claude"].calls] == ["rewrite_tweet", "rewrite_tweet"]


def test_approval_needs_the_exact_text_the_writer_saw(perry):
    e, d = by_key(perry, "ig:announce")
    with pytest.raises(RL.ActionError, match="changed since you saw it"):
        RL.approve(perry["st"], perry["proposed"], d["id"], "hstale", "tom@example.com")
    RL.approve(perry["st"], perry["proposed"], d["id"], PL.hash_text(d["proposed"]), "tom@example.com")
    assert e["status"] == "approved" and e["approved"]["text"] == d["proposed"]
    assert perry["st"]["log"][-1]["what"] == "approved"


def test_an_edit_that_breaks_a_rule_takes_a_second_press(perry):
    e, d = by_key(perry, "ig:live")
    text = d["proposed"].replace("is now available", "is a stunning print, now available")
    RL.edit(perry["st"], perry["proposed"], d["id"], text, "tom@example.com")
    assert e["status"] == "edited" and perry["st"]["log"][-1]["what"] == "edit"
    with pytest.raises(RL.NeedsConfirmation) as why:
        RL.approve(perry["st"], perry["proposed"], d["id"], PL.hash_text(text), "tom@example.com")
    assert [f["rule"] for f in why.value.findings] == ["banned"]
    RL.approve(perry["st"], perry["proposed"], d["id"], PL.hash_text(text), "tom@example.com", confirm=["banned"])
    assert e["approved"]["confirmed"] == ["banned"]


def test_a_tweet_over_xs_limit_cannot_be_approved(perry):
    e, d = by_key(perry, "twitter:announce")
    RL.edit(perry["st"], perry["proposed"], d["id"], d["template"], "tom@example.com")
    with pytest.raises(RL.ActionError, match="over X's limit"):
        RL.approve(perry["st"], perry["proposed"], d["id"], PL.hash_text(d["template"]), "tom@example.com")


def test_editing_an_approved_piece_takes_its_approval_and_put_back_restores_it(perry):
    e, d = by_key(perry, "ig:coming soon")
    RL.approve(perry["st"], perry["proposed"], d["id"], PL.hash_text(d["proposed"]), "tom@example.com")
    RL.edit(perry["st"], perry["proposed"], d["id"], d["proposed"] + "\n\nAnother line.", "tom@example.com")
    assert e["approved"] is None and e["previous"]["text"] == d["proposed"]
    RL.put_back(perry["st"], perry["proposed"], d["id"], "approved", "tom@example.com")
    assert e["status"] == "approved" and e["approved"]["text"] == d["proposed"] and e["edit"] is None


def test_a_change_to_the_details_asks_again_only_for_what_changed(perry):
    approve_all(perry)
    st, calls = perry["st"], len(perry["claude"].calls)
    e, d = by_key(perry, "ig:coming soon")
    RL.edit(st, perry["proposed"], d["id"], d["proposed"] + "\n\nMy own line.", "tom@example.com")
    RL.approve(st, perry["proposed"], d["id"], PL.hash_text(d["proposed"] + "\n\nMy own line."), "tom@example.com")
    st["facts"]["launch_at"], st["facts"]["closes_at"] = "2026-05-01T14:00", "2026-05-08T14:00"
    proposed, _ = RL.build(st, perry["n"].plan_rows(CID), perry["claude"], parallel=False)
    status = {p["key"]: p["status"] for p in st["pieces"]}
    changed = sorted(k for k, s in status.items() if s == "changed")
    assert "twitter:announce" in changed and "email:announce" in changed
    assert status["ig:coming soon"] == "approved"                    # its text doesn't carry the launch date
    assert all(RL.piece(st, p["id"])["previous"] for p in proposed if status[p["key"]] == "changed")
    again = perry["claude"].calls[calls:]
    assert [c["skill"] for c in again] == ["rewrite_tweet", "rewrite_tweet"]
    assert all("THE VERSION APPROVED LAST TIME" in c["user"] for c in again)


def test_an_edit_whose_proposal_changed_under_it_is_shown_beside_the_new_one(perry):
    st = perry["st"]
    e, d = by_key(perry, "ig:live")
    RL.edit(st, perry["proposed"], d["id"], d["proposed"].replace("Link in bio", "Find it via the link in bio"), "tom@example.com")
    st["facts"]["window"] = "48 hours"
    proposed, _ = RL.build(st, perry["n"].plan_rows(CID), perry["claude"], parallel=False)
    e = RL.piece(st, d["id"])
    assert e["stale_edit"] and e["status"] == "changed" and e["edit"]
    with pytest.raises(RL.ActionError, match="Choose your edit or the new text"):
        RL.approve(st, proposed, d["id"], PL.hash_text(e["edit"]), "tom@example.com")
    RL.choose(st, proposed, d["id"], "mine", "tom@example.com")
    RL.approve(st, proposed, d["id"], PL.hash_text(e["edit"]), "tom@example.com")
    assert RL.piece(st, d["id"])["approved"]["text"] == e["edit"]


def test_write_writes_approved_text_only_and_keeps_someone_elses_copy(perry):
    st, n = perry["st"], perry["n"]
    rows = n.plan_rows(CID)
    e, d = by_key(perry, "ig:announce")
    RL.approve(st, perry["proposed"], d["id"], PL.hash_text(d["proposed"]), "tom@example.com")
    someone = d["rows"][1]["id"]
    n.write_rows([{"id": someone, "text": "Written by a person in Notion."}])
    n.writes.clear()
    out = RL.write(st, n.plan_rows(CID), n, "tom@example.com")
    email, ed = by_key(perry, "email:announce")
    written = {rid for rid, _ in n.writes}
    assert written == {d["rows"][0]["id"]} | set(email["rows"])
    assert out["kept"] == [someone] and someone not in written
    assert set(out["unapproved"]) == {r for p in st["pieces"] if not p.get("approved") for r in p["rows"]}
    assert all(st["wrote"][rid] == PL.hash_text(t) for rid, t in n.writes)
    st["keep"][someone] = False                                    # the writer chose Replace
    n.writes.clear()
    RL.write(st, n.plan_rows(CID), n, "tom@example.com")
    assert [rid for rid, _ in n.writes] == [someone]


def test_a_row_that_already_holds_its_text_counts_as_written(perry):
    st, n = perry["st"], perry["n"]
    e, d = by_key(perry, "ig:announce")
    RL.approve(st, perry["proposed"], d["id"], PL.hash_text(d["proposed"]), "tom@example.com")
    for r in d["rows"]:
        n.write_rows([{"id": r["id"], "text": d["proposed"]}])       # written, but the reply was lost
    n.writes.clear()
    out = RL.write(st, n.plan_rows(CID), n, "tom@example.com")
    assert set(out["same"]) >= {r["id"] for r in d["rows"]}
    assert all(PL.tool_wrote(r, st["wrote"]) for r in n.plan_rows(CID) if r["id"] in out["same"])


def test_the_state_stays_well_inside_notions_limit(perry):
    approve_all(perry)
    assert size(perry["st"]) < 40


def test_the_log_keeps_what_an_edit_changed_not_the_whole_piece():
    d = RL.diff("Link in bio to get updates.\n\nSigned by the artist.", "Link in bio for updates.\n\nSigned by the artist.")
    assert d == [{"near": "Link in bio", "was": "to get", "now": "for"}]


def test_a_busy_seven_work_release_stays_inside_notions_limit():
    """Seven works with long product pages, every piece approved and then edited again, and a long
    thread: about half of the 100 pieces of text a property holds (measured at 50)."""
    import copy
    n = FakeNotion(fresh=True)
    fx = json.loads((FIX / "grayson-perry-tl-26" / "state.json").read_text(encoding="utf-8"))
    st = RL.new_state(n.campaign(CID))
    st["facts"].update(fx["facts"], artworks=7, **{f"title_{i}": f"The Changeling {i}" for i in range(1, 8)})
    st["email"] = dict(fx["blocks"], **{f"card_{i}": fx["blocks"]["card_1"].replace("Collect", f"Collect number {i},") for i in range(1, 8)})
    st["page"] = {"description": fx["page"]["description"] * 3, "medium": fx["page"]["medium"],
                  "more": [{"description": fx["page"]["description"] * 3, "medium": fx["page"]["medium"]} for _ in range(6)]}
    st.update(show_all=True, email_done={"by": "tom@example.com", "at": "2026-11-30T10:00:00Z"})
    proposed, _ = RL.build(st, n.plan_rows(CID), FakeClaude(defaults={"rewrite_tweet": tweets}), parallel=False)
    for d in proposed:
        e = RL.piece(st, d["id"])
        if e["status"] != "approved":
            try:
                RL.approve(st, proposed, d["id"], PL.hash_text(RL.current(e, d)), "tom@example.com")
            except RL.ActionError:
                pass
        RL.edit(st, proposed, d["id"], RL.current(RL.piece(st, d["id"]), d) + " Edited.", "tom@example.com")
    st["thread"] = [{"who": "me", "text": "Why has it dropped that line? " * 3, "at": "2026-11-30T10:00:00Z"}] * 60
    assert size(st) < 60
