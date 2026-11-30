"""The agent's other skills on the fake Claude: versions of the email, reading details, explaining
changes, lessons, and routing what the writer types. Each is held to the rules before anything is
shown."""
import json
import pathlib

from v2 import agent as A
from v2 import details as D
from v2 import release as RL
from v2.fakes import FakeClaude, default_claude

FIX = pathlib.Path(__file__).parent / "fixtures"
PERRY = json.loads((FIX / "grayson-perry-tl-26" / "state.json").read_text(encoding="utf-8"))
DALI = json.loads((FIX / "salvador-dali-le-26" / "state.json").read_text(encoding="utf-8"))
PAGES = RL.pages_text({"page": PERRY["page"]})


def version(**kw):
    v = {"angle": "What happens in the work", "shape": "classic", "qualifier": "", "opener": "",
         "hook": "‘The Changeling’ turns a folk tale towards the present. Its child is drawn with care, and the colour is bold.",
         "making": "To create the edition, printmakers at Make-Ready translated the design into a 9-colour silkscreen.",
         "cards": ["A child drawn as a symbol of modern youth, in vivid colour across the whole sheet."]}
    v.update(kw)
    return v


def test_a_classic_version_opens_on_the_house_frame_word_for_word():
    claude = FakeClaude().script("suggest_versions", {"versions": [version(qualifier="that carries a folk tale into the present")]})
    out = A.suggest_versions(claude, PERRY["facts"], PAGES, n=1)
    v = out["versions"][0]
    assert v["opener"] == D.opener_framed(PERRY["facts"], {"qualifier": "that carries a folk tale into the present", "hook": v["hook"]})
    assert out["dropped"] == [] and len(claude.calls) == 1


def test_a_version_that_breaks_a_rule_goes_back_once_then_is_dropped():
    bad = version(hook="‘The Changeling’ is a stunning print. Its child is drawn with care, and the colour is bold.")
    claude = FakeClaude().script("suggest_versions", {"versions": [version(), bad]}, {"versions": [bad]})
    out = A.suggest_versions(claude, PERRY["facts"], PAGES, n=2)
    assert len(out["versions"]) == 1 and "banned" in out["dropped"][0][0]
    assert "THESE VERSIONS BROKE RULES" in claude.calls[1]["user"] and "“stunning” is on the banned list" in claude.calls[1]["user"]


def test_a_version_put_right_the_second_time_is_kept():
    bad = version(making="Our printmakers made it by hand.")
    claude = FakeClaude().script("suggest_versions", {"versions": [bad]}, {"versions": [version()]})
    assert len(A.suggest_versions(claude, PERRY["facts"], PAGES, n=1)["versions"]) == 1


def test_cards_come_one_per_work():
    assert A._tidy_version(version(cards=["One.", "Two.", "Three.", "Four."]), DALI["facts"])["cards"] == ["One.", "Two.", "Three."]
    assert A._tidy_version(version(cards=["Only one."]), DALI["facts"])["cards"] == ["Only one.", "", ""]


def test_the_fake_writes_versions_the_rules_pass_for_every_fixture():
    for st in (PERRY, DALI, json.loads((FIX / "glenn-ligon-le-26" / "state.json").read_text(encoding="utf-8"))):
        out = A.suggest_versions(default_claude(), st["facts"], RL.pages_text({"page": st["page"]}))
        assert len(out["versions"]) == 3 and out["dropped"] == []


def test_details_read_from_a_reply_are_checked_for_their_form():
    claude = FakeClaude().script("read_details", {"fields": [
        {"key": "mechanic", "value": "Draw"}, {"key": "launch_at", "value": "next Thursday"}, {"key": "artworks", "value": "3"},
        {"key": "beneficiary", "value": "the Foundling Museum"}, {"key": "artist_voice", "value": "loud"}], "unclear": ["the price"]})
    out = A.read_details(claude, "It's a draw, three prints…", PERRY["facts"])
    assert out["fields"] == {"mechanic": "draw", "artworks": 3, "beneficiary": "the Foundling Museum"}
    assert out["unclear"] == ["the price", "launch_at: “next Thursday”", "artist_voice: “loud”"]


def test_every_change_gets_a_reason_or_a_question():
    changes = [{"part": "opener", "was": "the museum", "now": "the Foundling Museum"}, {"part": "story", "was": "stunning", "now": "vivid"}]
    claude = FakeClaude().script("explain_changes", {"changes": [{"i": 1, "reason": "“stunning” is on the banned list.", "question": ""}]})
    out = A.explain_changes(claude, changes)
    assert out[0] == {"i": 0, "reason": None, "question": "Why did you change “the museum”?"}
    assert out[1] == {"i": 1, "reason": "“stunning” is on the banned list.", "question": None}


def test_a_lesson_is_one_plain_sentence_within_the_rules():
    change = {"part": "opener", "was": "the museum", "now": "the Foundling Museum"}
    long = " ".join(["word"] * 45) + "."
    claude = FakeClaude().script("propose_lesson", {"lesson": long, "row_kind": "", "mechanic": ""},
                                 {"lesson": "Name the museum in full, as the Foundling Museum.", "row_kind": "email", "mechanic": ""})
    out = A.propose_lesson(claude, change, "It's a proper name.", "Grayson Perry")
    assert out == {"text": "Name the museum in full, as the Foundling Museum.", "row_kind": "email", "mechanic": ""}
    claude = FakeClaude().script("propose_lesson", *[{"lesson": "Make it stunning.", "row_kind": "", "mechanic": ""}] * 2)
    assert A.propose_lesson(claude, change, "Because.", "Grayson Perry") is None


def test_what_the_writer_types_is_routed_to_an_allowed_action_or_refused():
    actions = {"approve": "Approve this piece", "edit": "Edit this piece"}
    claude = FakeClaude().script("route_message", {"kind": "action", "action": "approve", "detail": "", "answer": ""},
                                 {"kind": "action", "action": "", "detail": "", "answer": ""},
                                 {"kind": "refuse", "action": "", "detail": "", "answer": ""},
                                 {"kind": "answer", "action": "", "detail": "", "answer": " ".join(["word"] * 120)})
    assert A.route_message(claude, "approve it", "plan", actions)["action"] == "approve"
    assert A.route_message(claude, "do the thing", "plan", actions)["kind"] == "refuse"
    refused = A.route_message(claude, "make it punchier", "plan", actions)
    assert refused["kind"] == "refuse" and "a template or a rule is changed by a person" in refused["answer"]
    assert len(A.route_message(claude, "why?", "plan", actions)["answer"].split()) == 90


def test_the_fakes_voice_passes_the_rules():
    hook = "Perry explores how technology shapes his generation."
    claude = default_claude()
    from v2 import rules as R
    out = A.voice(claude, hook, PERRY["facts"], R.Sources(PERRY["facts"], PAGES, ""))
    assert out["text"] == "I explore how technology shapes my generation."
