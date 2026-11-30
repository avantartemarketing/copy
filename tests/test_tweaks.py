"""The tweaks found by rule. On the twelve real releases the detectors fire on nothing V2 places:
V1's story was written to stand alone. V2's story is written in an email, after the opener, so it is
likely to lean on the opener ("It reimagines…"); those are the cases below."""
import json
import pathlib

import pytest
import yaml

import render
from bridge import _HEAD, brief_from_state, split_set
from v2 import provenance as P
from v2 import rules as R
from v2 import tweaks as T

ROOT = pathlib.Path(__file__).resolve().parents[1]
FIX = ROOT / "tests" / "fixtures"
PERRY = json.loads((FIX / "grayson-perry-tl-26" / "state.json").read_text(encoding="utf-8"))


def perry_with(**blocks):
    st = json.loads(json.dumps(PERRY))
    st["blocks"].update(blocks)
    return st, brief_from_state(st)


def sources(st, email=""):
    return R.Sources(st["facts"], st["page"]["description"], email, brief_from_state(st))


def _releases():
    out = []
    for p in sorted((ROOT / "briefs").glob("*.yaml")):
        b = yaml.safe_load(p.read_text(encoding="utf-8"))
        f = {"artist": b["artist"]["name"], "surname": b["artist"].get("surname", ""), "artworks": len(b["artworks"]),
             **{f"title_{i}": a["title"] for i, a in enumerate(b["artworks"], 1)}}
        out.append((p.stem, b, f))
    for d in sorted(FIX.iterdir()):
        st = json.loads((d / "state.json").read_text(encoding="utf-8"))
        out.append(("state:" + d.name, brief_from_state(st), st["facts"]))
    return out


@pytest.mark.parametrize("label,brief,facts", _releases(), ids=[r[0] for r in _releases()])
def test_nothing_fires_on_the_real_releases(label, brief, facts):
    src = R.Sources(facts, "", "", brief)
    for name in brief["outputs"]:
        if name not in _HEAD:
            continue                         # post-purchase files hold several emails, and V2 places none
        for it in split_set(name, render.render(brief, name)):
            assert T.find(it["text"], P.of_brief(it["text"], brief), facts, src, R.kind_of(name)) == [], (name, it["name"])


def test_a_story_that_leans_on_the_opener_gets_the_title_back():
    st, brief = perry_with(hook="It reimagines changeling folklore for the digital age, and is intended to be 'quite disturbing'.")
    piece = "Link in bio to get updates.\n\n" + st["blocks"]["hook"]
    found = T.find(piece, P.of_brief(piece, brief), st["facts"], sources(st), "caption")
    assert found == [{"kind": "sense", "after": piece.replace("\n\nIt reimagines", "\n\nThe Changeling reimagines"),
                      "why": "“It” opens a sentence that no longer follows what it pointed to"}]


def test_no_sense_tweak_where_the_line_before_names_the_work():
    st, brief = perry_with(hook="It reimagines changeling folklore for the digital age.")
    piece = "A closer look at ‘The Changeling’, a new print.\n\n" + st["blocks"]["hook"]
    assert T.find(piece, P.of_brief(piece, brief), st["facts"], sources(st), "caption") == []


def test_this_print_becomes_the_print():
    st, brief = perry_with(hook="This print reimagines changeling folklore for the digital age.")
    piece = "Link in bio to get updates.\n\n" + st["blocks"]["hook"]
    found = T.find(piece, P.of_brief(piece, brief), st["facts"], sources(st), "caption")
    assert found[0]["after"].endswith("The print reimagines changeling folklore for the digital age.")


def test_a_clause_the_opener_already_gave_is_dropped_from_the_story():
    opener = "We're delighted to announce ‘The Changeling’ by Grayson Perry, which carries a folk tale into the digital age."
    story = "The Changeling portrays a child as a symbol of modern youth, which carries a folk tale into the digital age."
    st, brief = perry_with(hook=story)
    piece = opener + "\n\n" + story
    found = T.find(piece, P.of_brief(piece, brief), st["facts"], sources(st, opener + " " + story), "email")
    assert [f["kind"] for f in found] == ["repetition"]
    assert found[0]["after"].endswith("The Changeling portrays a child as a symbol of modern youth.")


def test_a_title_opening_the_next_sentence_becomes_it():
    piece = "‘The Changeling’ is a new print by Grayson Perry. The Changeling reimagines changeling folklore."
    st, brief = perry_with()
    found = T.find(piece, P.of_brief(piece, brief), st["facts"], sources(st), "caption")
    assert found[0]["after"] == "‘The Changeling’ is a new print by Grayson Perry. It reimagines changeling folklore."


def test_fields_and_lists_are_not_prose():
    piece = "Subject: Grayson Perry – a new print\nPreview: a new print by Grayson Perry\n\n· Signed by the artist\n· Signed by the artist"
    assert T.repetition(piece) == []
