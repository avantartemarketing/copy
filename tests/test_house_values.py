"""What the writer is never asked for: the release's link, the advisor who signs, the early access
code and the framing offer. The copy carries a stand-in for each, to be filled in when a piece is
built or scheduled, and nothing in V2 lets a writer or the agent set them."""
import json
import pathlib
import re

from bridge import brief_from_state, split_set
from render import render
from validate import x_len as raw_x_len
from v2 import agent as A
from v2 import details as D
from v2 import release as RL
from v2 import routes
from v2 import rules as R

FIX = pathlib.Path(__file__).parent / "fixtures"
PERRY = json.loads((FIX / "grayson-perry-tl-26" / "state.json").read_text(encoding="utf-8"))
NEW = {k: v for k, v in PERRY["facts"].items() if k not in D.HOUSE_KEYS}      # Perry, as V2 now starts a release


def _brief(facts):
    state = {"facts": facts, "page": PERRY["page"], "lead": 0, "edits": {}, "blocks": PERRY["blocks"]}
    return brief_from_state({"facts": D.tidy(facts), "blocks": PERRY["blocks"], "page": PERRY["page"], "lead": 0,
                             "dates": {}, "opener": PERRY["blocks"].get("opener", "")}), state


def test_a_release_starts_with_the_stand_ins():
    f = D.tidy(NEW)
    assert (f["link"], f["advisor"], f["early_access_code"], f["framing_code"], f["framing_percent"]) == (
        "[link]", "Sam", "000-000", "[framing code]", 10)
    assert D.tidy({"link": "", "framing_code": ""})["link"] == "[link]"       # a blank one, as older releases hold
    assert D.tidy(D.tidy(NEW)) == D.tidy(NEW)


def test_a_value_a_release_already_holds_is_kept():
    f = D.tidy(dict(PERRY["facts"], framing_code="Perry-0426-10", advisor="Curtis"))
    assert f["link"] == "https://avantarte.co/grayson-perry" and f["framing_code"] == "Perry-0426-10" and f["advisor"] == "Curtis"


def test_the_writer_is_not_asked_for_them_and_cannot_set_them():
    shown = {k for k, _ in routes.FIELDS}
    assert not shown & set(D.HOUSE_KEYS) and not set(A.DETAIL_KEYS) & set(D.HOUSE_KEYS)
    state = {"campaign": {"id": "c"}, "facts": D.tidy(NEW), "log": [], "stage": "details"}

    class Svc:
        claude = None

        def all_lessons(self):
            return []
    routes.apply(Svc(), state, "details.set", {"fields": {"link": "https://example.com/x", "advisor": "Curtis",
                                                          "early_access_code": "123-456", "framing_code": "X", "framing_percent": 20,
                                                          "handle": "graysonperry"}}, "tom@example.com")
    assert state["facts"]["handle"] == "graysonperry"
    assert (state["facts"]["link"], state["facts"]["advisor"], state["facts"]["early_access_code"],
            state["facts"]["framing_code"], state["facts"]["framing_percent"]) == ("[link]", "Sam", "000-000", "[framing code]", 10)


def test_tweets_end_with_the_links_stand_in_and_count_it_as_a_link():
    brief, _ = _brief(NEW)
    tweets = [i["text"] for i in split_set("twitter-set", render(brief, "twitter-set"))]
    assert tweets and all(t.rstrip().endswith("[link]") for t in tweets)
    soon = next(t for t in tweets if "on the horizon" in t)
    assert R.x_len(soon) == raw_x_len(soon) + 23 - len("[link]") == raw_x_len(soon.replace("[link]", "https://avantarte.co/grayson-perry"))
    assert R.x_len("no link here") == raw_x_len("no link here")


def test_a_rewrite_is_asked_for_the_stand_in_and_passes_with_it():
    brief, _ = _brief(NEW)
    orig = next(i["text"] for i in split_set("twitter-set", render(brief, "twitter-set")) if i["name"] == "announce")
    message, (low, high, ceiling), floor = A.tweet_brief(orig, NEW, PERRY["blocks"])
    assert "square brackets and all: [link]\n" in message
    with_link, _, floor_with_link = A.tweet_brief(orig, PERRY["facts"], PERRY["blocks"])
    assert floor == floor_with_link and "exactly as given: https://avantarte.co/grayson-perry\n" in with_link
    tweet = ("Announcing ‘The Changeling’, a new limited edition silkscreen print by Grayson Perry in support of the "
             "Foundling Museum, which reimagines changeling folklore.\n\nLaunches 30 April at 14:00 UK time: [link]")
    assert R.check_rewrite(tweet, NEW, PERRY["blocks"], orig, R.Sources(NEW, PERRY["page"]["description"], "", brief)) == []
    missing = R.check_rewrite(tweet.replace(": [link]", "."), NEW, PERRY["blocks"], orig, R.Sources(NEW, "", "", brief))
    assert any(f["message"] == "Has the link" for f in missing)


def test_emails_carry_the_framing_offer_with_its_stand_in_and_are_signed_sam():
    brief, _ = _brief(NEW)
    email = render(brief, "email-set")
    assert "enjoy 10% off our in-house framing on your first purchase using the code [framing code] at checkout." in email
    assert re.search(r"^Sam$", email, flags=re.M) and "[advisor]" not in email
    with_code, _ = _brief(dict(NEW, framing_code="Perry-0426-10"))             # one a release already holds
    assert "using the code Perry-0426-10 at checkout." in render(with_code, "email-set")


def test_v1s_renderer_gets_the_stand_ins_from_v2():
    state = {"facts": dict(NEW, link="", framing_code=""), "page": PERRY["page"], "lead": 0, "blocks": PERRY["blocks"], "edits": {}}
    sent = RL.v1(dict(state, **{k: PERRY[k] for k in PERRY if k not in state}))["facts"]
    assert sent["link"] == "[link]" and sent["framing_code"] == "[framing code]"
