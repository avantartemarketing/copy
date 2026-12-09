"""The details, a section at a time: each section is confirmed on its own, what is missing is asked for
one thing at a time, a stand-in such as “TBC” counts as missing, and what the writer types is kept in
the conversation beside the question it answered."""
import pytest

from v2 import agent as A
from v2 import details as D
from v2 import routes
from v2.fakes import FakeClaude, default_claude

SOTH = {"name": "Alec Soth - TBC TL 2027", "dates": {"launch": "2027-02-16"}}


class Svc:
    def __init__(self, claude=None):
        self.claude = claude or default_claude()

    def all_lessons(self):
        return []


def state():
    return {"campaign": {"id": "c", "name": SOTH["name"]}, "facts": D.from_campaign(SOTH), "stage": "details", "log": [], "thread": []}


def act(st, action, **args):
    return routes.apply(Svc(), st, action, args, "tom@example.com")


def test_a_stand_in_counts_as_missing():
    for v in ("", None, "TBC", "tbc", "Title TBC", "TBD", "To be confirmed", "N/A", "?", "–"):
        assert D.is_missing(v), v
    for v in ("Untitled", "The Changeling", "TBC Gallery Print", "None", 1):
        assert not D.is_missing(v), v


def test_the_sections_and_what_each_still_needs():
    secs = {s["key"]: s for s in D.sections(D.from_campaign(SOTH))}
    assert list(secs) == ["artist", "work", "sale", "support"]
    assert secs["artist"]["missing"] == ["handle"] and secs["work"]["missing"] == ["title_1", "edition_phrase"]
    assert secs["sale"]["missing"] == [] and secs["support"]["missing"] == []
    shown = {f["key"] for s in secs.values() for f in s["fields"]}
    assert not shown & set(D.HOUSE_KEYS) and {"launch_at", "closes_at", "mechanic", "window"} == {f["key"] for f in secs["sale"]["fields"]}


def test_a_release_of_several_works_needs_each_title():
    f = dict(D.from_campaign(SOTH), artworks=3, title_1="One", title_2="", title_3="TBC")
    work = D.sections(f)[1]
    assert [x["key"] for x in work["fields"]][:3] == ["title_1", "title_2", "title_3"] and work["fields"][1]["label"] == "Title 2"
    assert work["missing"] == ["title_2", "title_3", "edition_phrase"]
    assert D.question("title_2", f) == "What is the second work called?"
    assert D.question("title_3", f) == "What is the third work called? The campaign in Notion has it as “TBC”."


def test_one_thing_is_asked_for_at_a_time_in_the_section_the_writer_is_on():
    st = state()
    dv = routes.details_view(st)
    assert dv["current"] == "artist" and dv["ask"] == {"key": "handle", "question": "What is Alec Soth's Instagram handle?", "stand_in": ""}
    assert dv["missing"] == ["handle", "title_1", "edition_phrase"]
    act(st, "details.read", reply="@alecsoth")
    assert st["facts"]["handle"] == "alecsoth" and routes.details_view(st)["ask"] is None
    assert [(t["who"], t["text"], t["section"]) for t in st["thread"]] == [
        ("agent", "What is Alec Soth's Instagram handle?", "artist"), ("me", "@alecsoth", "artist")]
    act(st, "details.confirm", section="artist")
    dv = routes.details_view(st)
    assert dv["current"] == "work" and dv["ask"]["question"] == "What is the work called? The campaign in Notion has it as “TBC”."
    act(st, "details.read", reply="Dog Days, Bogotá")
    assert st["facts"]["title_1"] == "Dog Days, Bogotá"
    assert routes.details_view(st)["ask"]["key"] == "edition_phrase"


def test_a_section_with_something_missing_cannot_be_confirmed():
    st = state()
    with pytest.raises(routes.ActError, match="Still to give: Instagram"):
        act(st, "details.confirm", section="artist")
    with pytest.raises(routes.ActError):
        act(st, "details.confirm", section="nowhere")
    assert st["stage"] == "details" and not st.get("details_done")


def test_the_last_section_confirmed_goes_on_and_an_earlier_one_can_be_reopened():
    st = state()
    act(st, "details.set", fields={"handle": "alecsoth", "title_1": "Dog Days, Bogotá", "edition_phrase": "a new limited edition print"})
    for sec in ("artist", "work", "sale"):
        act(st, "details.confirm", section=sec)
    assert st["stage"] == "details" and routes.details_view(st)["current"] == "support"
    act(st, "details.reopen", section="work")
    assert routes.details_view(st)["current"] == "work" and st["details_done"] == ["artist", "sale"]
    act(st, "details.confirm", section="work")
    act(st, "details.confirm", section="support")
    assert st["stage"] == "descriptions" and all(s["done"] for s in routes.details_view(st)["sections"])
    with pytest.raises(routes.ActError):
        act(st, "details.reopen", section="work")


def test_confirming_with_no_section_still_confirms_them_all():
    st = state()
    act(st, "details.confirm")
    assert st["stage"] == "descriptions"


def test_what_could_not_be_placed_is_said_back():
    st = state()
    claude = FakeClaude().script("read_details", {"fields": [], "unclear": ["the blue one"]})
    routes.apply(Svc(claude), st, "details.read", {"reply": "the blue one"}, "tom@example.com")
    assert st["thread"][-1]["who"] == "agent" and st["thread"][-1]["text"].startswith("I wasn't sure about this: “the blue one”.")
    assert "THE AGENT HAD JUST ASKED FOR: handle\nWhat is Alec Soth's Instagram handle?" in claude.calls[0]["user"]


def test_the_agent_is_told_what_it_had_just_asked_for():
    claude = FakeClaude().script("read_details", {"fields": [{"key": "title_1", "value": "Dog Days, Bogotá"}], "unclear": []})
    out = A.read_details(claude, "Dog Days, Bogotá", D.from_campaign(SOTH), asked="title_1")
    assert out["fields"] == {"title_1": "Dog Days, Bogotá"}
    assert "THE AGENT HAD JUST ASKED FOR: title_1\nWhat is the work called?" in claude.calls[0]["user"]
    plain = FakeClaude().script("read_details", {"fields": [], "unclear": []})
    A.read_details(plain, "it's a draw", D.from_campaign(SOTH))
    assert "THE AGENT HAD JUST ASKED" not in plain.calls[0]["user"]


def test_a_title_still_to_come_can_be_left_as_it_is():
    """“TBC” is asked about, never a wall: the writer may say to leave it, and go on."""
    st = state()
    act(st, "details.set", fields={"handle": "alecsoth"})
    act(st, "details.confirm", section="artist")
    assert routes.details_view(st)["ask"]["stand_in"] == "TBC"
    with pytest.raises(routes.ActError):
        act(st, "details.keep", key="edition_phrase")            # not the one being asked for
    act(st, "details.keep", key="title_1")
    dv = routes.details_view(st)
    assert dv["ask"]["key"] == "edition_phrase" and dv["ask"]["stand_in"] == "" and st["facts"]["title_1"] == "TBC"
    assert st["thread"][-1]["text"] == "Leave it as TBC for now."
    with pytest.raises(routes.ActError):
        act(st, "details.keep", key="edition_phrase")            # a blank can't be left
    act(st, "details.set", fields={"edition_phrase": "a new limited edition print"})
    act(st, "details.confirm", section="work")
    assert routes.details_view(st)["current"] == "sale"


def test_restart_starts_the_conversation_again_and_keeps_what_v2_wrote_to_the_plan():
    class Backend:
        def campaign(self, cid):
            return {"id": "c", "name": "Alec Soth - Dog Days TL 2027", "dates": {"launch": "2027-03-01"}}

    class WithBackend(Svc):
        backend = Backend()

    st = state()
    act(st, "details.set", fields={"handle": "alecsoth", "edition_phrase": "a new limited edition print"})
    act(st, "details.confirm", section="artist")
    act(st, "details.read", reply="Dog Days, Bogotá")
    st.update(rev=7, stage="plan", wrote={"row-1": "abc"}, versions=[{"id": "v1"}], chosen="v1")
    routes.apply(WithBackend(), st, "restart", {}, "tom@example.com")
    assert st["stage"] == "details" and st["rev"] == 7 and st["wrote"] == {"row-1": "abc"}
    assert st["facts"]["title_1"] == "Dog Days" and st["facts"]["handle"] == "" and st["facts"]["launch_at"].startswith("2027-03-01")
    assert st["thread"] == [] and st["versions"] == [] and st["chosen"] is None and not st.get("details_done")
    assert st["log"][-1]["what"] == "restarted" and routes.details_view(st)["current"] == "artist"
