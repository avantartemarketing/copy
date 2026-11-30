"""The agent's proposals for Perry's plan, on the fake Claude: tweets over X's limit written again,
the story in the first person on the artist's own channels when it names the artist, tweaks found
by rule, and what is left waiting for the writer when Claude's answers fail."""
import json
import pathlib

from validate import x_len
from v2 import claude as C
from v2 import plan as PL
from v2 import rules as R
from v2.fakes import FakeClaude

FIX = pathlib.Path(__file__).parent / "fixtures"

BRAND = ("Announcing ‘The Changeling’, a new limited edition silkscreen print by Grayson Perry in support of the "
         "Foundling Museum, which reimagines changeling folklore.\n\nLaunches 30 April at 14:00 UK time: https://avantarte.co/grayson-perry")
ARTIST = ("Announcing ‘The Changeling’, my new limited edition silkscreen print with Avant Arte in support of the "
          "Foundling Museum, which reimagines changeling folklore.\n\nLaunches 30 April at 14:00 UK time: https://avantarte.co/grayson-perry")


def perry(hook=None):
    st = json.loads((FIX / "grayson-perry-tl-26" / "state.json").read_text(encoding="utf-8"))
    rows = json.loads((FIX / "grayson-perry-tl-26" / "rows.json").read_text(encoding="utf-8"))
    if hook:
        st["blocks"]["hook"] = hook
    st["dates"] = PL.plan_dates(rows, st["facts"], show_all=True)
    pieces = PL.pieces(PL.place(rows, st, show_all=True))
    src = R.Sources(st["facts"], st["page"]["description"], "", None)
    return st, pieces, src


def tweets(user):
    return {"tweet": ARTIST if "the artist's own tweet" in user else BRAND}


def by_key(out):
    return {p["key"]: p for p in out}


def test_the_two_tweets_over_xs_limit_are_written_again():
    st, pieces, src = perry()
    claude = FakeClaude(defaults={"rewrite_tweet": tweets})
    out = by_key(PL.propose(pieces, st, claude, src, parallel=False))
    assert out["twitter:announce"]["proposed"] == BRAND and out["artist-twitter:announce"]["proposed"] == ARTIST
    assert [c["kind"] for c in out["twitter:announce"]["changes"]] == ["rewrite"]
    assert all(x_len(p["proposed"]) <= 280 for k, p in out.items() if k.startswith(("twitter", "artist-twitter")))
    assert [c["skill"] for c in claude.calls] == ["rewrite_tweet", "rewrite_tweet"]
    changed = [k for k, p in out.items() if p["changes"]]
    assert sorted(changed) == ["artist-twitter:announce", "twitter:announce"]


def test_a_story_naming_the_artist_goes_into_the_first_person_on_their_channels():
    hook = "Perry portrays a child as a symbol of modern youth. His print reimagines changeling folklore for the digital age."
    voiced = "I portray a child as a symbol of modern youth. My print reimagines changeling folklore for the digital age."
    st, pieces, src = perry(hook)
    claude = FakeClaude(defaults={"rewrite_tweet": tweets}).script("voice", {"text": voiced})
    out = by_key(PL.propose(pieces, st, claude, src, parallel=False))
    assert voiced in out["artist-ig:announce"]["proposed"] and hook not in out["artist-ig:announce"]["proposed"]
    assert out["artist-ig:announce"]["changes"][0]["kind"] == "voice"
    assert hook in out["ig:announce"]["proposed"]                   # the brand's own channels keep the story as written
    assert claude.calls[0]["skill"] == "voice" and sum(c["skill"] == "voice" for c in claude.calls) == 1


def test_a_voice_draft_that_changes_more_goes_back_then_waits():
    hook = "Perry portrays a child as a symbol of modern youth."
    st, pieces, src = perry(hook)
    claude = FakeClaude(defaults={"rewrite_tweet": tweets}).script(
        "voice", {"text": "I depict a child as a symbol of modern youth."}, {"text": "I show a child as a symbol of youth."})
    out = by_key(PL.propose(pieces, st, claude, src, parallel=False))
    assert "WHAT WAS WRONG" in [c for c in claude.calls if c["skill"] == "voice"][1]["user"]
    assert out["artist-ig:announce"]["waiting"]["kind"] == "voice"
    assert hook in out["artist-ig:announce"]["proposed"]


def test_a_rewrite_that_fails_twice_waits_for_the_writer_over_the_limit():
    st, pieces, src = perry()
    bad = BRAND.replace("which reimagines", "a stunning print which reimagines")
    claude = FakeClaude(defaults={"rewrite_tweet": {"tweet": bad}})
    out = by_key(PL.propose(pieces, st, claude, src, parallel=False))
    p = out["twitter:announce"]
    assert p["waiting"]["kind"] == "rewrite" and p["proposed"] == p["template"] and x_len(p["proposed"]) > 280
    assert any(f["rule"] == "banned" for f in p["waiting"]["findings"])


def test_claude_failing_is_kept_on_the_piece():
    st, pieces, src = perry()
    claude = FakeClaude().script("rewrite_tweet", C.Refused("Claude declined to write this."), C.Unavailable("busy"))
    out = by_key(PL.propose(pieces, st, claude, src, parallel=False))
    assert {out["twitter:announce"]["waiting"]["findings"][0]["message"], out["artist-twitter:announce"]["waiting"]["findings"][0]["message"]} \
        == {"Claude declined to write this.", "busy"}


def test_a_story_that_leans_on_the_opener_is_made_to_stand_alone_by_rule():
    hook = "It portrays a child as a symbol of modern youth, and reimagines changeling folklore for the digital age."
    st, pieces, src = perry(hook)
    out = PL.propose(pieces, st, FakeClaude(defaults={"rewrite_tweet": tweets}), src, parallel=False)
    sense = [(p["key"], c) for p in out for c in p["changes"] if c["kind"] == "sense"]
    assert sense, "the story opens on “It” after a line that doesn't name the work somewhere in the plan"
    for key, c in sense:
        assert "The Changeling portrays a child" in c["after"], key
    assert all(not p["changes"] or p["proposed"] != p["template"] for p in out)


def test_running_side_by_side_gives_the_same_answer():
    st, pieces, src = perry()
    one = PL.propose(pieces, st, FakeClaude(defaults={"rewrite_tweet": tweets}), src, parallel=False)
    two = PL.propose(pieces, st, FakeClaude(defaults={"rewrite_tweet": tweets}), src, parallel=True)
    assert [p["proposed"] for p in one] == [p["proposed"] for p in two]
