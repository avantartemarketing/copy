"""The tweet rewrite, on the fake Claude: the target is in the message, the server counts, a draft
over its band or breaking a rule goes back once with what was wrong, and a second failure leaves
nothing to show."""
import json
import pathlib

import pytest

from bridge import brief_from_state, split_set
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


def test_a_draft_over_its_band_goes_back_once_with_its_count():
    claude = FakeClaude().script("rewrite_tweet", {"tweet": LONGER}, {"tweet": SHORT})
    out = A.rewrite_tweet(claude, ORIG, F, B, SRC)
    assert out["tweet"] == SHORT and out["attempts"] == 2
    assert f"YOUR LAST DRAFT ({x_len(LONGER)} characters" in claude.calls[1]["user"]
    assert "the target is 180 to 220" in claude.calls[1]["user"]


def test_the_second_draft_stands_over_the_band_if_it_breaks_no_rule():
    claude = FakeClaude().script("rewrite_tweet", {"tweet": LONGER}, {"tweet": LONGER})
    out = A.rewrite_tweet(claude, ORIG, F, B, SRC)
    assert out["tweet"] == LONGER and out["attempts"] == 2


def test_a_draft_that_drops_the_date_goes_back_with_the_finding():
    no_date = SHORT.replace("30 April", "the end of April")
    claude = FakeClaude().script("rewrite_tweet", {"tweet": no_date}, {"tweet": SHORT})
    out = A.rewrite_tweet(claude, ORIG, F, B, SRC)
    assert out["tweet"] == SHORT
    assert "launch date, 30 April" in claude.calls[1]["user"]


def test_two_failures_leave_nothing_to_show():
    bad = SHORT.replace("which reimagines", "a stunning print which reimagines")
    claude = FakeClaude().script("rewrite_tweet", {"tweet": bad}, {"tweet": bad})
    out = A.rewrite_tweet(claude, ORIG, F, B, SRC)
    assert out["tweet"] is None and out["attempts"] == 2
    assert any(f["rule"] == "banned" for f in out["findings"])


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
