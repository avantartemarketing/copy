"""The rules V2 holds copy to: what blocks Claude's copy, what only warns, and the limits on each tweak.
Most cases come from the Perry, Ligon and Dalí fixtures."""
import json
import pathlib

import pytest

from bridge import brief_from_state, split_set
from render import render
from v2 import details as D
from v2 import provenance as P
from v2 import rules as R

FIX = pathlib.Path(__file__).parent / "fixtures"


def state(slug):
    return json.loads((FIX / slug / "state.json").read_text(encoding="utf-8"))


PERRY = state("grayson-perry-tl-26")
DALI = state("salvador-dali-le-26")
PERRY_BRIEF = brief_from_state(PERRY)


def item(brief, setname, name, kind=None):
    return next(i["text"] for i in split_set(setname, render(brief, setname))
                if i["name"] == name and (kind is None or i.get("kind") == kind))


def sources(st=PERRY, email=""):
    page = st["page"]
    pages = "\n".join([page["description"], page["medium"]] + [m["description"] + "\n" + m["medium"] for m in page["more"]])
    return R.Sources(st["facts"], pages, email, brief_from_state(st))


def rules_of(findings, severity=None):
    return {f["rule"] for f in findings if severity is None or f["severity"] == severity}


# ------------------------------------------------------------------ what all copy keeps
def test_style_blocks_what_v1_blocks():
    found = R.style("A stunning print — truly iconic! Its color is gray. Why not?")
    assert {"banned", "style", "exclamation", "question"} <= rules_of(found, "block")
    assert any("US spelling “color”" in f["message"] for f in found)


def test_house_lines_that_break_a_rule_on_purpose_pass():
    assert not R.blocking(R.style("Great choice! What is an edition?"))


def test_a_long_sentence_blocks_and_an_aside_only_warns():
    long = " ".join(["word"] * 36) + "."
    assert "long-sentence" in rules_of(R.style(long), "block")
    assert rules_of(R.style("It was made – slowly – by hand."), "warn") == {"aside"}


def test_names_and_numbers_must_be_sourced_and_the_writers_email_counts():
    src = sources()
    assert "number" in rules_of(R.sourced("Printed in 12 colours.", src))
    assert "name" in rules_of(R.sourced("It was printed in Lisbon.", src))
    assert not R.sourced("It was printed in Lisbon.", sources(email="We printed it in Lisbon."))
    assert not R.sourced("The work uses 9 colours, as Perry wanted.", src)


def test_ten_words_lifted_from_a_product_page_block():
    page = PERRY["page"]["description"]
    ten = " ".join(page.split()[:10])
    assert "lifted" in rules_of(R.lift(ten, sources()))
    assert not R.lift(" ".join(page.split()[:9]), sources())


# ------------------------------------------------------------------ by kind, where V1's markers are gone
def test_a_split_tweet_over_xs_limit_is_caught():
    tweet = item(PERRY_BRIEF, "twitter-set", "announce")
    assert "tweet-length" in rules_of(R.check_piece(tweet, "tweet", sources()), "block")


def test_captions_need_link_in_bio_and_no_url():
    assert {"caption-bio", "caption-url"} <= rules_of(R.kind_rules("Buy it at https://avantarte.com.", "caption"))
    assert not R.kind_rules("Link in bio to get updates.", "caption")
    assert "tweet-bio" in rules_of(R.kind_rules("Link in bio.", "tweet"))


def test_kinds_by_channel():
    assert [R.kind_of(c) for c in ("Twitter", "Artist Twitter", "AA Email", "IG Main · Post", "Artist IG · Story", "SMS")] == \
        ["tweet", "tweet", "email", "caption", "", ""]


def test_the_writers_words_are_sourced_and_a_tweak_is_judged_by_what_it_adds():
    """House text names things no release's details hold (the Welcome email lists past artists), so
    a tweak is held to what it introduces, and a piece left as it is introduces nothing."""
    src = sources()
    for key in ("hook", "making", "card_1"):
        assert not R.sourced(PERRY["blocks"][key], src), key
    welcome = item(PERRY_BRIEF, "email-set", "Welcome (TL Flow)")
    assert R.sourced(welcome, src)
    for setname in ("ig-set", "twitter-set", "email-set", "broadcast-set"):
        for it in split_set(setname, render(PERRY_BRIEF, setname)):
            assert R.introduced(it["text"], it["text"], "", src) == [], (setname, it["name"])


# ------------------------------------------------------------------ the email, part by part
def test_perrys_own_email_parts_pass():
    src, f, b = sources(), PERRY["facts"], PERRY["blocks"]
    opener = D.opener_framed(f, b)
    assert not R.blocking(R.check_email_part("opener", opener, f, b, src))
    for key in ("hook", "making", "card_1"):
        assert not R.blocking(R.check_email_part(key, b[key], f, b, src)), key


@pytest.mark.parametrize("opener,rule", [
    ("We're delighted to announce our latest collaboration with Perry – The Changeling, a new print.", "opener-name"),
    ("We're delighted to announce our latest collaboration with Grayson Perry – The Changeling, a new print.", "opener-edition"),
    ("We're delighted to announce our latest collaboration with Grayson Perry, a new limited edition print", "opener-stop"),
    ("Grayson Perry made a new limited edition print. It is good.", "opener-sentence"),
    ("Grayson Perry presents [the work] in a new limited edition print.", "opener-brackets"),
])
def test_opener_rules(opener, rule):
    assert rule in rules_of(R.check_email_part("opener", opener, PERRY["facts"], PERRY["blocks"], sources()), "block")


def test_three_works_named_in_the_opener_block():
    f, b = DALI["facts"], DALI["blocks"]
    opener = "In our latest collaboration, the Salvador Dalí Estate presents The Phantom Cart and two other new limited edition prints."
    assert "opener-works" in rules_of(R.check_email_part("opener", opener, f, b, sources(DALI)))


def test_the_production_line_names_the_printmakers_the_house_way():
    src, f, b = sources(), PERRY["facts"], PERRY["blocks"]
    assert "make-ready" in rules_of(R.check_email_part("making", "Our printmakers made it by hand at Make-Ready.", f, b, src))
    assert "we" in rules_of(R.check_email_part("making", "We made it with printmakers at Make-Ready.", f, b, src))


def test_cards_with_several_works():
    f, b = DALI["facts"], dict(DALI["blocks"])
    b["card_2"] = b["card_1"]
    found = rules_of(R.check_email_part("card_2", b["card_2"], f, b, sources(DALI)))
    assert "card-same" in found
    assert "card-edition" in rules_of(R.check_email_part("card_1", "A limited edition print of a cart in the desert.", f, b, sources(DALI)))


def test_qualifier_rules():
    f, b, src = PERRY["facts"], PERRY["blocks"], sources()
    found = rules_of(R.check_email_part("qualifier", "made with Grayson Perry for the Foundling Museum.", f, b, src))
    assert {"qualifier-stop", "qualifier-artist", "qualifier-beneficiary"} <= found


# ------------------------------------------------------------------ tweets written again
GOOD = ("Announcing ‘The Changeling’, a new limited edition silkscreen print by Grayson Perry in support of the "
        "Foundling Museum, which reimagines changeling folklore for the digital age.\n\n"
        "Launches 30 April at 14:00 UK time: https://avantarte.co/grayson-perry")


def test_a_good_rewrite_passes_the_checklist_and_the_rules():
    orig = item(PERRY_BRIEF, "twitter-set", "announce")
    assert all(c["ok"] or not c["need"] for c in R.tweet_checklist(GOOD, PERRY["facts"], PERRY["blocks"], orig))
    assert not R.blocking(R.check_rewrite(GOOD, PERRY["facts"], PERRY["blocks"], orig, sources()))


def test_a_rewrite_missing_the_date_or_with_a_participle_sentence_fails():
    orig = item(PERRY_BRIEF, "twitter-set", "announce")
    no_date = GOOD.replace("30 April", "the end of April")
    found = R.check_rewrite(no_date, PERRY["facts"], PERRY["blocks"], orig, sources())
    assert any("launch date" in f["message"] for f in found)
    caption = GOOD.replace(", which reimagines", ".\n\nReimagining")
    assert any("participle" in c["text"] and not c["ok"] for c in R.tweet_checklist(caption, PERRY["facts"], PERRY["blocks"], orig))


def test_a_rewrite_over_its_ceiling_goes_back():
    orig = item(PERRY_BRIEF, "twitter-set", "announce")
    long = GOOD.replace("for the digital age", "for the digital age and its generation")
    assert 240 < R.x_len(long) <= 280
    assert "tweet-ceiling" in rules_of(R.check_rewrite(long, PERRY["facts"], PERRY["blocks"], orig, sources()))


def test_the_time_is_a_must_have_only_where_the_tweet_has_room_for_it():
    """The must-haves, the time and forty characters for the idea must come in under 240. Perry's do;
    Dalí's three titles don't, so his tweet may leave the time out, and its floor doesn't count it."""
    orig = item(PERRY_BRIEF, "twitter-set", "announce")
    dali_orig = item(brief_from_state(DALI), "twitter-set", "announce")
    assert R.tweet_time(PERRY["facts"], PERRY["blocks"]) == "14:00 UK time"
    assert R.tweet_needs_time(PERRY["facts"], PERRY["blocks"], orig)
    assert not R.tweet_needs_time(DALI["facts"], DALI["blocks"], dali_orig)

    def time_item(state, o):
        return next(c for c in R.tweet_checklist("", state["facts"], state["blocks"], o) if c["text"].startswith("Gives the time"))
    assert time_item(PERRY, orig)["need"] is True and time_item(DALI, dali_orig)["need"] is False
    with_time = R.tweet_floor(PERRY["facts"], PERRY["blocks"], orig)
    assert with_time + R.ROOM <= R.CEILING
    assert R.tweet_floor(DALI["facts"], DALI["blocks"], dali_orig) + R.x_len(" at 14:00 UK time") + R.ROOM > R.CEILING


def test_the_target_moves_up_only_where_the_must_haves_force_it():
    orig = item(PERRY_BRIEF, "twitter-set", "announce")
    assert R.tweet_target(R.tweet_floor(PERRY["facts"], PERRY["blocks"], orig)) == (180, 220, 240)
    dali_orig = item(brief_from_state(DALI), "twitter-set", "announce")
    floor = R.tweet_floor(DALI["facts"], DALI["blocks"], dali_orig)
    low, high, ceiling = R.tweet_target(floor)
    assert 180 < low < high == ceiling == 240
    assert R.tweet_target(230) == (250, 280, 280)


def test_the_voiced_story_may_not_name_the_artist():
    assert "voice-names" in rules_of(R.check_voiced("Perry's print explores youth.", PERRY["blocks"]["hook"], PERRY["facts"]))
    assert not R.blocking(R.check_voiced("My print explores youth.", PERRY["blocks"]["hook"], PERRY["facts"]))


# ------------------------------------------------------------------ the three tweaks
def segs(text, brief=PERRY_BRIEF):
    return P.of_brief(text, brief)


def tweak(kind, before, after, brief=PERRY_BRIEF, st=PERRY, piece_kind=""):
    return R.check_tweak(kind, before, after, segs(before, brief), st["facts"], sources(st), piece_kind)


def voice_brief(hook):
    st = json.loads(json.dumps(PERRY))
    st["blocks"]["hook"] = hook
    return brief_from_state(st), st


def test_voice_swaps_the_artist_for_i_and_makes_the_verb_agree():
    hook = "Perry explores how technology shapes his generation. The artist's print is intended to disturb."
    brief, st = voice_brief(hook)
    before = "A closer look.\n\n" + hook
    after = "A closer look.\n\nI explore how technology shapes my generation. My print is intended to disturb."
    assert tweak("voice", before, after, brief, st) == []


def test_voice_may_do_nothing_else():
    hook = "Perry explores how technology shapes his generation."
    brief, st = voice_brief(hook)
    before = "A closer look.\n\n" + hook
    assert rules_of(tweak("voice", before, "A closer look.\n\nI examine how technology shapes my generation.", brief, st)) == {"tweak-limits"}
    assert rules_of(tweak("voice", before, "My closer look.\n\nI explore how technology shapes my generation.", brief, st)) == {"tweak-limits"}


def test_repetition_drops_a_second_mention_only():
    before = "Released in support of the Foundling Museum. A new print. Released in support of the Foundling Museum."
    assert tweak("repetition", before, "Released in support of the Foundling Museum. A new print.") == []
    first = tweak("repetition", before, "A new print. Released in support of the Foundling Museum.")
    assert "tweak-limits" in rules_of(first)


def test_repetition_may_put_it_for_a_repeated_title():
    before = "‘The Changeling’ is a new print. The Changeling reimagines folklore."
    assert tweak("repetition", before, "‘The Changeling’ is a new print. It reimagines folklore.") == []
    assert rules_of(tweak("repetition", before, "‘The Changeling’ is a new print. This work reimagines folklore.")) == {"tweak-limits"}


def test_sense_names_what_a_pointing_word_pointed_to():
    hook = "It reimagines changeling folklore for the digital age."
    brief, st = voice_brief(hook)
    before = "Link in bio.\n\n" + hook
    assert tweak("sense", before, "Link in bio.\n\nThe Changeling reimagines changeling folklore for the digital age.", brief, st) == []
    five = tweak("sense", before, "Link in bio.\n\nThe new Changeling print by Perry reimagines changeling folklore for the digital age.", brief, st)
    assert "tweak-limits" in rules_of(five)
    other = tweak("sense", before, "Link in bio.\n\nThe Victorians reimagines changeling folklore for the digital age.", brief, st)
    assert "tweak-limits" in rules_of(other)


def test_a_tweak_may_not_make_a_piece_worse():
    before = "Released in support of the Foundling Museum. A new print. Released in support of the Foundling Museum."
    after = "Released in support of the Foundling Museum. A stunning new print."
    found = tweak("repetition", before, after)
    assert "tweak-limits" in rules_of(found)


def test_the_copy_toolkits_vocabulary_is_held_to_what_the_agent_writes():
    def said(text, facts=None):
        return [(f["rule"], f["severity"]) for f in R.toolkit(text, facts)]
    for bad in ("a limited print edition by Perry", "this silkscreen print edition", "a new screenprint on paper", "each one hand-signed",
                "available to purchase from Monday", "Buy now", "Sign up for updates", "a timed release", "releasing next week",
                "a collaboration by Grayson Perry"):
        assert said(bad) == [("toolkit", "block")], bad
    for fine in ("a new limited edition silkscreen print by Grayson Perry", "signed by the artist and individually numbered",
                 "launching on 30 April at 14:00 UK time", "a time-limited edition", "our latest collaboration with Perry",
                 "printed on 410gsm Somerset paper", "an edition of 50", "Buy a print", "released in 1932", "Matt Black's studio"):
        assert said(fine) == [], fine
    for note in ("the release opens on Monday", "each edition is numbered", "one of 50 prints", "a set of 3 works", "finished in matt varnish"):
        assert said(note) == [("toolkit-note", "warn")], note
    # what the details themselves give is the writer's to keep
    assert said("a new screenprint by Perry", {"edition_phrase": "a new screenprint"}) == []


def test_a_version_or_a_rewrite_that_breaks_the_toolkit_is_stopped_and_a_whole_piece_is_not():
    orig = item(PERRY_BRIEF, "twitter-set", "announce")
    part = "The edition is a hand-signed screenprint, available to purchase for one week."
    assert {"toolkit"} <= rules_of(R.check_email_part("making", part, PERRY["facts"], PERRY["blocks"], sources()))
    tweet = ("Announcing ‘The Changeling’, a new limited edition silkscreen print by Grayson Perry in support of the Foundling Museum, "
             "available to purchase for one week.\n\nLaunches 30 April at 14:00 UK time: https://avantarte.co/grayson-perry")
    assert "toolkit" in rules_of(R.check_rewrite(tweet, PERRY["facts"], PERRY["blocks"], orig, sources()))
    # the templates' own lines still say "Sign up for updates"; a piece as it goes out is not held to the toolkit
    assert "toolkit" not in rules_of(R.check_piece(orig, "tweet", sources()))
