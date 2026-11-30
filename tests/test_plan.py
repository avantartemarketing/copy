"""The plan engine, against V1's own rules and three real plans.

Perry's plan (a past release, so nothing in it is ticked "Needs copy") is read with every row shown:
79 rows, 33 of them placed into 28 pieces (five are pairs of identical rows, approved once), two
whose shape the templates don't make for a timed release, and 44 left to the writer. The mock had
drawn 34 rows and three pairs from an earlier reading of the plan."""
import json
import pathlib
import subprocess

import pytest

from v2 import plan as PL

ROOT = pathlib.Path(__file__).resolve().parents[1]
FIX = ROOT / "tests" / "fixtures"


def load(slug):
    st = json.loads((FIX / slug / "state.json").read_text(encoding="utf-8"))
    rows = json.loads((FIX / slug / "rows.json").read_text(encoding="utf-8"))
    return st, rows


def placed(slug, show_all=False, by_hand=None):
    st, rows = load(slug)
    st["dates"] = PL.plan_dates(rows, st["facts"], by_hand, show_all)
    pl = PL.place(rows, st, by_hand, show_all)
    return st, rows, pl, PL.pieces(pl)


def count(pl, status):
    return sum(1 for p in pl if p["status"] == status)


# ------------------------------------------------------------------ V1's mark, bit for bit
def test_hash_text_matches_v1s_javascript():
    page = (ROOT / "tool" / "copy-generator.html").read_text(encoding="utf-8")
    lines = [line for line in page.splitlines() if line.startswith(("const normText", "const hashText"))]
    assert len(lines) == 2
    js = "\n".join(lines)
    samples = ["", "Hello", "Line one  \r\nLine two\t\n", "﻿BOM either side﻿", "emoji 🎨, ‘quotes’ – a dash",
               "a no-break space \n", "\x1cnot white space to JavaScript\x1c", "  \n\n  spaced  \n  ",
               load("grayson-perry-tl-26")[0]["blocks"]["hook"]]
    script = js + f"\nconsole.log(JSON.stringify({json.dumps(samples)}.map(hashText)));"
    out = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == [PL.hash_text(s) for s in samples]


def test_keep_or_replace_as_v1():
    row = {"id": "r1", "has_copy": True, "copy": "Someone wrote this.\n"}
    assert PL.keep_of(row) is True                                    # a person's copy stays
    assert PL.keep_of(row, wrote={"r1": PL.hash_text("Someone wrote this.")}) is False   # the tool's own is replaced
    assert PL.keep_of(row, keep={"r1": False}) is False               # the writer chose Replace
    assert PL.keep_of({"id": "r2", "has_copy": False, "copy": ""}) is False
    assert PL.row_same(row, "Someone wrote this.  ") and not PL.row_same(row, "Other.")


# ------------------------------------------------------------------ families, shapes, guesses
@pytest.mark.parametrize("channel,fam", [("IG Main · Post", "ig"), ("IG Ins · Post", "ig"), ("Twitter", "twitter"),
                                         ("AA Email", "email"), ("Artist IG · Post", "artist-ig"), ("Artist Twitter", "artist-twitter"),
                                         ("IG Main · Broadcast", "broadcast"), ("IG Main · Story", ""), ("Partner IG  · Post", ""), ("", "")])
def test_families(channel, fam):
    assert PL.family(channel) == fam


@pytest.mark.parametrize("channel,name,keys", [
    ("IG Main · Post", "Announcement", ["ig:announce"]),
    ("IG Main · Post", "Available now", ["ig:live"]),
    ("Twitter", "Teaser", ["twitter:coming soon"]),
    ("AA Email", "Early Access (TL Flow)", ["email:early_tl"]),
    ("AA Email", "Announcement (TL Non-flow)", ["email:announce"]),
    ("AA Email", "Deep dive (TL Flow)", []),
    ("IG Main · Post", "Reminder - last chance", ["ig:still time", "ig:last chance"]),
])
def test_guesses(channel, name, keys):
    row = {"id": "x", "channel": channel, "name": name}
    assert PL.guesses(row, [row], {}) == keys


def test_a_second_sustain_is_the_artists_words_when_there_is_a_quote():
    a, b = {"id": "a", "channel": "IG Main · Post", "name": "Sustain"}, {"id": "b", "channel": "IG Main · Post", "name": "Sustain"}
    assert PL.guesses(b, [a, b], {"quote": "Beauty and seriousness…"}) == ["ig:sustain 2"]
    assert PL.guesses(b, [a, b], {}) == ["ig:sustain"]


# ------------------------------------------------------------------ the three plans
def test_perry_with_every_row_shown():
    st, rows, pl, ps = placed("grayson-perry-tl-26", show_all=True)
    assert len(rows) == 82 and len(pl) == 79
    assert (count(pl, "placed"), count(pl, "unused"), count(pl, "yours"), count(pl, "question")) == (33, 2, 44, 0)
    assert len(ps) == 28 and sum(len(p["rows"]) for p in ps) == 33
    assert sorted(p["key"] for p in ps if len(p["rows"]) > 1) == ["email:announce", "email:live", "ig:announce", "ig:live", "ig:still time"]
    assert [p["n"] for p in ps] == list(range(1, 29))
    dates = [min(r["live_date"] for r in p["rows"]) for p in ps]
    assert dates == sorted(dates) and dates[0] == "2026-04-02"
    assert len({p["id"] for p in ps}) == 28


def test_perry_respects_needs_copy_unless_every_row_is_shown():
    _, _, pl, ps = placed("grayson-perry-tl-26")
    assert pl == [] and ps == []


def test_the_plans_dates_reach_the_templates():
    st, rows = load("grayson-perry-tl-26")
    d = PL.plan_dates(rows, st["facts"], show_all=True)
    assert d["social"]["coming_soon_at"] == "2026-04-02" and d["email"]["announce_at"] == "2026-04-08"


@pytest.mark.parametrize("slug,shown,placed_rows,yours,n_pieces", [
    ("glenn-ligon-le-26", 18, 12, 6, 11),
    ("salvador-dali-le-26", 10, 7, 3, 6),
])
def test_the_draw_releases(slug, shown, placed_rows, yours, n_pieces):
    _, _, pl, ps = placed(slug)
    assert (len(pl), count(pl, "placed"), count(pl, "yours"), len(ps)) == (shown, placed_rows, yours, n_pieces)
    assert [p["key"] for p in ps if len(p["rows"]) > 1] == ["ig:announce"]


def test_a_row_two_shapes_fit_is_a_question():
    st, rows = load("grayson-perry-tl-26")
    row = {"id": "q", "channel": "IG Main · Post", "name": "Reminder - last chance", "copy": "", "has_copy": False,
           "needs_copy": None, "live_date": "2026-05-06", "phase": ""}
    p = PL.place([row], st, show_all=True)[0]
    assert p["status"] == "question" and p["choices"] == ["ig:still time", "ig:last chance"]


def test_a_row_placed_by_hand():
    st, rows = load("grayson-perry-tl-26")
    story = next(r for r in rows if r["channel"].strip() == "IG Main · Story")
    by_hand = {story["id"]: "ig:live"}
    p = next(p for p in PL.place(rows, st, by_hand, show_all=True) if p["row"]["id"] == story["id"])
    assert p["status"] == "placed" and p["key"] == "ig:live" and p["by_hand"]
    p = next(p for p in PL.place(rows, st, {story["id"]: ""}, show_all=True) if p["row"]["id"] == story["id"])
    assert p["status"] == "yours"


def test_a_draw_has_no_now_live():
    st, rows = load("salvador-dali-le-26")
    row = {"id": "l", "channel": "IG Main · Post", "name": "Now Live", "copy": "", "has_copy": False, "needs_copy": True,
           "live_date": "2026-09-11", "phase": ""}
    assert PL.place([row], st)[0]["status"] == "unused"
