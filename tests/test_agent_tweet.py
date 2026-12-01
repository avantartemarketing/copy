"""The tweet rewrite, on the fake Claude: the target is in the message with what it must say and
what it may leave out, the server counts, a draft over its band or breaking a rule goes back with
every draft so far and what was wrong, and four failures leave nothing to show."""
import json
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))

from bridge import brief_from_state, split_set
from make_fixtures import state_from_brief
from render import render
from validate import x_len
from v2 import agent as A
from v2 import claude as C
from v2 import rules as R
from v2.fakes import FakeClaude

FIX = pathlib.Path(__file__).parent / "fixtures"
PERRY = json.loads((FIX / "grayson-perry-tl-26" / "state.json").read_text(encoding="utf-8"))
F, B = PERRY["facts"], PERRY["blocks"]
ORIG = next(i["text"] for i in split_set("twitter-set", render(brief_from_state(PERRY), "twitter-set")) if i["name"] == "announce")
SRC = R.Sources(F, PERRY["page"]["description"], "", brief_from_state(PERRY))

SHORT = ("Announcing ‘The Changeling’, a new limited edition silkscreen print by Grayson Perry in support of the "
         "Foundling Museum, which reimagines changeling folklore.\n\nLaunches 30 April at 14:00 UK time: https://avantarte.co/grayson-perry")
LONGER = SHORT.replace("which reimagines changeling folklore", "which reimagines changeling folklore for the digital age")


def test_the_samples_are_where_the_tests_need_them():
    assert x_len(ORIG) > 280
    assert 180 <= x_len(SHORT) <= 220 < x_len(LONGER) <= 240


def test_a_draft_inside_its_band_stands_first_time():
    claude = FakeClaude().script("rewrite_tweet", {"tweet": SHORT})
    out = A.rewrite_tweet(claude, ORIG, F, B, SRC)
    assert out["tweet"] == SHORT and out["attempts"] == 1 and out["target"] == [180, 220, 240]
    assert len(claude.calls) == 1


def test_the_message_gives_the_target_and_the_words_left_for_the_idea():
    claude = FakeClaude().script("rewrite_tweet", {"tweet": SHORT})
    A.rewrite_tweet(claude, ORIG, F, B, SRC, lessons=["Keep the museum's full name."])
    user = claude.calls[0]["user"]
    assert "aim for 180 to 220 characters as X counts them, and never more than 240" in user
    assert "words." in user and "Keep the museum's full name." in user
    assert claude.calls[0]["system"] == A.prompt("rewrite_tweet")


def test_a_draft_over_its_band_goes_back_with_its_count_and_how_much_to_cut():
    claude = FakeClaude().script("rewrite_tweet", {"tweet": LONGER}, {"tweet": SHORT})
    out = A.rewrite_tweet(claude, ORIG, F, B, SRC)
    assert out["tweet"] == SHORT and out["attempts"] == 2
    again = claude.calls[1]["user"]
    assert f"Draft 1 ({x_len(LONGER)} characters as X counts them):\n{LONGER}" in again
    assert f"the target is 180 to 220, so cut at least {x_len(LONGER) - 220}" in again


def test_a_draft_over_its_band_keeps_going_back_up_to_four_drafts():
    claude = FakeClaude().script("rewrite_tweet", {"tweet": LONGER}, {"tweet": LONGER}, {"tweet": LONGER}, {"tweet": SHORT})
    out = A.rewrite_tweet(claude, ORIG, F, B, SRC)
    assert out["tweet"] == SHORT and out["attempts"] == 4 and len(claude.calls) == 4
    assert all(f"Draft {i} (" in claude.calls[3]["user"] for i in (1, 2, 3))      # every earlier draft, not only the last


def test_the_shortest_draft_that_breaks_no_rule_stands_if_none_reaches_the_band():
    shorter = LONGER.replace(" for the digital age", " for our age")
    assert 220 < x_len(shorter) < x_len(LONGER)
    claude = FakeClaude().script("rewrite_tweet", {"tweet": LONGER}, {"tweet": shorter}, {"tweet": LONGER}, {"tweet": LONGER})
    out = A.rewrite_tweet(claude, ORIG, F, B, SRC)
    assert out["tweet"] == shorter and out["length"] == x_len(shorter) and out["attempts"] == 4
    assert len(claude.calls) == A.MAX_DRAFTS == 4


def test_a_draft_that_drops_the_date_goes_back_named_as_missing():
    no_date = SHORT.replace("30 April", "the end of April")
    claude = FakeClaude().script("rewrite_tweet", {"tweet": no_date}, {"tweet": SHORT})
    out = A.rewrite_tweet(claude, ORIG, F, B, SRC)
    assert out["tweet"] == SHORT
    assert "A must-have is missing: it must give the launch date, 30 April." in claude.calls[1]["user"]


def test_a_draft_that_drops_limited_edition_is_told_to_say_it():
    """The checklist's label, “Says limited edition”, reads as if the draft says it: on 30 November no
    second draft put it back. The redraft is told it is missing."""
    without = SHORT.replace("a new limited edition silkscreen print", "a new silkscreen print")
    claude = FakeClaude().script("rewrite_tweet", {"tweet": without}, {"tweet": SHORT})
    out = A.rewrite_tweet(claude, ORIG, F, B, SRC)
    assert out["tweet"] == SHORT and out["attempts"] == 2
    again = claude.calls[1]["user"]
    assert "A must-have is missing: it must say “limited edition”." in again
    assert "- Says limited edition" not in again


def test_four_failures_leave_nothing_to_show():
    bad = SHORT.replace("which reimagines", "a stunning print which reimagines")
    claude = FakeClaude().script("rewrite_tweet", *[{"tweet": bad}] * 4)
    out = A.rewrite_tweet(claude, ORIG, F, B, SRC)
    assert out["tweet"] is None and out["attempts"] == 4 and len(out["drafts"]) == 4
    assert any(f["rule"] == "banned" for f in out["findings"])


def test_a_failure_from_claude_after_a_draft_that_stands_keeps_that_draft():
    claude = FakeClaude().script("rewrite_tweet", {"tweet": LONGER}, C.CutOff)
    out = A.rewrite_tweet(claude, ORIG, F, B, SRC)
    assert out["tweet"] == LONGER and out["attempts"] == 1


def test_a_failure_from_claude_with_no_draft_that_stands_reaches_the_caller():
    bad = SHORT.replace("which reimagines", "a stunning print which reimagines")
    claude = FakeClaude().script("rewrite_tweet", {"tweet": bad}, C.CutOff)
    with pytest.raises(C.CutOff):
        A.rewrite_tweet(claude, ORIG, F, B, SRC)


def test_the_message_asks_only_for_what_the_checklist_needs():
    """What the checklist doesn't hold this tweet to (how long it is on sale) is offered, to use only
    if it fits. Perry's tweet has room for the time, so the time is asked for and the floor counts it."""
    message, _, floor = A.tweet_brief(ORIG, F, B)
    must = message.split("IT MUST SAY:")[1].split("ONLY IF IT FITS")[0]
    offered = message.split("ONLY IF IT FITS")[1].split("LENGTH:")[0]
    assert R.tweet_needs_time(F, B, ORIG)
    assert ("- How to act: it launches on 30 April at 14:00 UK time, ending with this link exactly as given: "
            "https://avantarte.co/grayson-perry") in must
    assert "one week" not in must and "- How long it is on sale: one week." in offered and "The time" not in offered
    assert "- The edition: a new limited edition silkscreen print." in must
    assert "How the release describes the edition" not in message          # Perry's edition line already says it
    assert f"The must-haves above come to about {floor}" in message and floor + R.ROOM <= 220


def test_a_draft_that_drops_the_time_goes_back_where_the_tweet_has_room_for_it():
    no_time = SHORT.replace(" at 14:00 UK time", "")
    claude = FakeClaude().script("rewrite_tweet", {"tweet": no_time}, {"tweet": SHORT})
    out = A.rewrite_tweet(claude, ORIG, F, B, SRC)
    assert out["tweet"] == SHORT and out["attempts"] == 2
    assert "A must-have is missing: it must give the time, 14:00 UK time." in claude.calls[1]["user"]


def test_nothing_is_offered_where_nothing_is_optional():
    """A draw with room for its time and an edition line that says “limited edition” has no extras."""
    st = state_from_brief("maurizio-cattelan-le-26")
    brief = brief_from_state(st)
    orig = next(i["text"] for i in split_set("twitter-set", render(brief, "twitter-set")) if i["name"] == "announce")
    message, _, _ = A.tweet_brief(orig, st["facts"], st["blocks"])
    assert "ONLY IF IT FITS" not in message and "IT MUST SAY:" in message and "\n\nLENGTH: aim for" in message
    assert " UK time, ending with this link exactly as given: " in message


def test_an_edition_line_that_repeats_the_title_is_offered_not_required():
    """Robert Longo's brief gives the edition as “from his acclaimed 'Men in the Cities' series”, which
    repeats the series in his title and never says “limited edition”, though the checklist needs it.
    Asked for that line, “limited edition” and the draw's time together, no draft of the brand's tweet
    came under its 240 ceiling on 1 December. A tweet must say only what the checklist needs, which is
    what the floor counts; the release's own line and the time are there to use only if they fit."""
    st = state_from_brief("robert-longo-le-26")
    facts, blocks, brief = st["facts"], st["blocks"], brief_from_state(st)
    orig = next(i["text"] for i in split_set("twitter-set", render(brief, "twitter-set")) if i["name"] == "announce")
    line = "from his acclaimed 'Men in the Cities' series"
    assert line in orig                                                    # the template's tweet carries it
    assert R.tweet_edition(facts) == "a new limited edition print"
    assert R.tweet_edition(F) == "a new limited edition silkscreen print"  # a line that says it is kept as given
    message, (low, high, ceiling), floor = A.tweet_brief(orig, facts, blocks)
    must = message.split("IT MUST SAY:")[1].split("ONLY IF IT FITS")[0]
    offered = message.split("ONLY IF IT FITS")[1].split("LENGTH:")[0]
    assert "- The edition: a new limited edition print." in must and line not in must and "17:00" not in must
    assert f"- How the release describes the edition: {line}." in offered and "- The time: 17:00 UK time." in offered
    assert "never say again what the work's title already says" in offered
    plain = ("Announcing ‘Untitled (Sandy, from the series “Men in the Cities”)’, a new limited edition print by "
             "Robert Longo in support of Vote.org.\n\nCloses 29 September: https://avantarte.co/robert-longo")
    assert R.check_rewrite(plain, facts, blocks, orig, R.Sources(facts, "", "", brief)) == []
    assert abs(x_len(plain) - floor) <= 2 and floor + 40 <= ceiling == 240   # what is asked for fits, with room for the idea


def test_an_em_dash_is_put_right_before_the_check():
    dashed = SHORT.replace("Museum, which", "Museum—which")
    claude = FakeClaude().script("rewrite_tweet", {"tweet": dashed}, {"tweet": dashed})
    first = A.rewrite_tweet(claude, ORIG, F, B, SRC)["drafts"][0]["tweet"]
    assert "—" not in first and "Museum – which" in first


@pytest.mark.parametrize("error", [C.Refused, C.CutOff, C.BadAnswer, C.Unavailable])
def test_claudes_own_failures_reach_the_caller(error):
    claude = FakeClaude().script("rewrite_tweet", error)
    with pytest.raises(error):
        A.rewrite_tweet(claude, ORIG, F, B, SRC)


def test_the_schema_is_fit_for_structured_outputs():
    assert C.schema_problems(A.TWEET_SCHEMA) == []
    assert C.schema_problems({"type": "object", "properties": {"x": {"type": "string", "maxLength": 3}}}) == [
        "$: an object needs additionalProperties false", "$.x: “maxLength” is not supported"]


def test_the_real_client_says_plainly_when_no_key_is_set(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("V2_ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(C.NotConfigured):
        C.Claude().ask("rewrite_tweet", "system", "user", A.TWEET_SCHEMA)


def test_the_key_can_come_under_v2s_own_name(monkeypatch):
    """A Claude Code cloud session never sees ANTHROPIC_API_KEY, so there the key goes in as V2_ANTHROPIC_API_KEY."""
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setenv("V2_ANTHROPIC_API_KEY", "sk-test")
    assert C.api_key() == "sk-test"
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-server")
    assert C.api_key() == "sk-server"
