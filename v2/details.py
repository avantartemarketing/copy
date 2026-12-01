"""A release's details: the fields V1's page keeps as `facts`, tidied as the page tidies them, the
defaults taken from the campaign in Notion, the values derived from them that the rules and the
tweet checklist read, and the opener frames. Ported from tool/copy-generator.html (line numbers in
brackets) so that V2 and V1 agree on every one of them.
"""
import datetime
import re

# the details a new release starts with (blankRelease, 318)
DEFAULT_FACTS = {
    "artist": "", "collab_with": "", "ordinal": "latest", "handle": "", "x_handle": "", "surname": "", "link": "",
    "artist_voice": "first person", "title_1": "", "is_series": "no", "series_name": "", "artworks": 1,
    "edition_phrase": "", "unit": "print", "made_at_mr": "yes", "mechanic": "timed", "window": "one week",
    "launch_at": "", "closes_at": "", "beneficiary": "", "beneficiary_handle": "", "advisor": "Sam",
    "early_access_code": "000-000", "framing_code": "", "framing_percent": 10,
    "f1": "Signed by the artist", "f2": "Individually numbered", "f3": "Free worldwide shipping", "f4": "", "f5": "",
    "quote": "", "bio": "",
}
# What the writer is never asked for (since 1 December): the release's link, the advisor who signs,
# the early access code, and the framing offer. They are filled in when a piece is built or
# scheduled, so the copy carries a stand-in: tweets end with LINK, the early access code is 000-000,
# the advisor is Sam, and the framing offer is always there, with FRAMING_CODE for its code. A value
# a release already holds (one started before then, or a fixture) is kept.
LINK = "[link]"
FRAMING_CODE = "[framing code]"
HOUSE_KEYS = ("link", "advisor", "early_access_code", "framing_code", "framing_percent")

# fields typed on one line: the page collapses their white space as they are typed (912-942)
SINGLE_LINE = {"artist", "collab_with", "handle", "x_handle", "surname", "link", "series_name", "edition_phrase",
               "unit", "window", "beneficiary", "beneficiary_handle", "advisor", "early_access_code", "framing_code",
               "f1", "f2", "f3", "f4", "f5"} | {f"title_{i}" for i in range(1, 25)}

_DATE = re.compile(r"(\d{4}-\d{2}-\d{2})(?:[T ](\d{2}:\d{2}))?")


def fix_dashes(text):
    """Never an em dash: a spaced en dash, unspaced only between two numbers (fixDashes, 1657)."""
    t = re.sub(r"\s*—\s*", " – ", text or "")
    return re.sub(r"(\S)\s*–\s*(\S)", lambda m: f"{m[1]}–{m[2]}" if m[1].isdigit() and m[2].isdigit() else f"{m[1]} – {m[2]}", t)


def tidy(facts):
    """The details as the page keeps them: defaults filled in, one-line fields on one line."""
    out = dict(DEFAULT_FACTS)
    out.update({k: v for k, v in (facts or {}).items() if v is not None})
    for k in SINGLE_LINE & out.keys():
        if isinstance(out[k], str):
            out[k] = re.sub(r"\s+", " ", out[k]).strip()
    out["link"] = out["link"] or LINK
    out["framing_code"] = out["framing_code"] or FRAMING_CODE
    return out


# ------------------------------------------------------------------ the details, a section at a time
# The writer confirms the details a section at a time, and is asked for what is missing one thing at
# a time. Each section: its key, what the agent calls it, its fields, and which of them it needs.
SECTIONS = [
    ("artist", "The artist", ["artist", "collab_with", "ordinal", "handle", "x_handle", "artist_voice", "quote", "bio"], ["artist", "handle"]),
    ("work", "The work", ["title_1", "artworks", "edition_phrase", "unit", "made_at_mr"], ["title_1", "edition_phrase"]),
    ("sale", "How it is sold, and when", ["mechanic", "window", "launch_at", "closes_at"], ["launch_at", "closes_at"]),
    ("support", "In support of", ["beneficiary", "beneficiary_handle"], []),
]
LABELS = {"artist": "Artist", "collab_with": "Collaboration with", "ordinal": "Which collaboration", "title_1": "Title",
          "artworks": "Works", "edition_phrase": "Edition phrase", "unit": "Unit", "mechanic": "Mechanic", "window": "Window",
          "launch_at": "Opens", "closes_at": "Closes", "handle": "Instagram", "x_handle": "X", "beneficiary": "In support of",
          "beneficiary_handle": "Its Instagram", "artist_voice": "The artist posts in", "made_at_mr": "Printed at Make-Ready",
          "quote": "The artist's words", "bio": "Bio"}
_STAND_IN = re.compile(r"^(?:(?:title|name|work|artist)\W+)?(?:tbc|tbd|tba|to be (?:confirmed|decided|announced)|n/?a|\?+|[-–—.…]+)$", re.I)
_NTH = ["", "first", "second", "third", "fourth", "fifth", "sixth", "seventh"]


def is_missing(value):
    """Whether a needed detail is still to give: blank, or a stand-in such as “TBC”, which a campaign's
    name in Notion often carries where the title will go."""
    v = str(value if value is not None else "").strip()
    return not v or bool(_STAND_IN.match(v))


def label(key):
    return LABELS.get(key) or (f"Title {key[6:]}" if key.startswith("title_") else key)


def sections(facts, kept=()):
    """The details in their sections, as [{key, label, fields: [{key, label, value}], missing: [keys]}].
    A release of several works needs a title for each. `kept` are the details whose stand-in the
    writer has said to leave for now (a title that really is still to come)."""
    f = tidy(facts)
    try:
        works = max(1, min(7, int(f.get("artworks") or 1)))
    except (TypeError, ValueError):
        works = 1
    out = []
    for key, name, keys, needed in SECTIONS:
        if key == "work" and works > 1:
            titles = [f"title_{i}" for i in range(1, works + 1)]
            keys, needed = titles + [k for k in keys if k != "title_1"], titles + [k for k in needed if k != "title_1"]
        out.append({"key": key, "label": name, "fields": [{"key": k, "label": label(k), "value": f.get(k, "")} for k in keys],
                    "missing": [k for k in needed if is_missing(f.get(k)) and not (k in (kept or ()) and str(f.get(k) or "").strip())]})
    return out


def question(key, facts):
    """What the agent asks for one missing detail."""
    f = tidy(facts)
    had = str(f.get(key) or "").strip()
    said = f" The campaign in Notion has it as “{had}”." if had else ""
    if key == "artist":
        return "Who is the artist?" + said
    if key == "handle":
        return f"What is {f['artist'] or 'the artist'}'s Instagram handle?"
    if key.startswith("title_"):
        n, works = int(key[6:]), int(f.get("artworks") or 1)
        return (f"What is the {_NTH[n]} work called?" if works > 1 else "What is the work called?") + said
    if key == "edition_phrase":
        return "How should the copy name the edition? Something like “a new limited edition silkscreen print”."
    if key == "launch_at":
        return ("When does the draw open?" if f["mechanic"] == "draw" else "When does it launch?") + " The date and the time, in UK time."
    if key == "closes_at":
        return ("When does the draw close?" if f["mechanic"] == "draw" else "When does it close?") + " The date and the time, in UK time."
    return f"What is the {label(key).lower()}?"


# ------------------------------------------------------------------ defaults from the campaign
def notion_date(value):
    """A date as the campaigns database gives it, which is text and sometimes a Python dict's repr
    ("{'start': '2026-04-02', ...}"), as 'YYYY-MM-DDTHH:MM': the time is 14:00 when none is given."""
    m = _DATE.search(value or "")
    if not m:
        return ""
    return f"{m[1]}T{m[2] or '14:00'}"


def _plus_days(at, days):
    try:
        t = datetime.datetime.fromisoformat(at)
    except ValueError:
        return ""
    return (t + datetime.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M")


def from_campaign(campaign, facts=None):
    """The details a campaign's name and dates give, under what is already there (prefillFromName,
    2148; prefillDates, 2156). Names read 'Artist - Title TL 2026'. A draw opens at the announcement
    and closes at the launch; a timed release opens at the launch and closes after a week, or two
    days for a 48-hour window. Dates are UK times, as the campaigns database means them."""
    f = tidy(facts)
    name = (campaign or {}).get("name") or ""
    parts = re.split(r"\s+[-–]\s+", name)
    artist = parts[0].strip() if parts else ""
    rest = re.sub(r"\b20\d\d\b", "", re.sub(r"\b(TL|LE)\b.*$", "", " - ".join(parts[1:]), flags=re.I)).strip()
    if artist and not f["artist"]:
        f["artist"] = artist
        f["collab_with"] = f["collab_with"] or artist
    if rest and not f["title_1"]:
        f["title_1"] = rest
    if re.search(r"\bLE\b", name):
        f["mechanic"] = "draw"
    d = {k: notion_date(v) for k, v in ((campaign or {}).get("dates") or {}).items()}
    if f["mechanic"] == "draw":
        if not f["launch_at"] and d.get("announce"):
            f["launch_at"] = d["announce"]
        if not f["closes_at"] and d.get("launch"):
            f["closes_at"] = d["launch"]
    else:
        if not f["launch_at"] and (d.get("launch") or d.get("live")):
            f["launch_at"] = d.get("launch") or d.get("live")
        if not f["closes_at"] and f["launch_at"]:
            f["closes_at"] = _plus_days(f["launch_at"], 2 if f["window"] == "48 hours" else 7)
    return f


# ------------------------------------------------------------------ what the details imply (D(), 390)
def _join(xs):
    xs = [x for x in xs if x]
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1] if xs else ""


def _when(v):
    try:
        t = datetime.datetime.fromisoformat((v or "").strip())
    except ValueError:
        return None
    return t


def derived(facts, blocks=None):
    """The values the page derives from the details: names as the copy writes them, the works, the
    dates and times as the copy writes them, and what the opener's frame already says."""
    f, b = tidy(facts), blocks or {}
    hook = (b.get("hook") or "").strip()
    d = {"draw": f["mechanic"] == "draw"}
    d["surname"] = f["surname"].strip() or ((f["artist"].strip().split() or [""])[-1])
    d["named"] = f["artist"] + (f" (@{f['handle']})" if f["handle"] else "")
    d["named_x"] = f["artist"] + (f" (@{f['x_handle']})" if f["x_handle"] else "")
    n = max(1, min(24, int(round(float(f["artworks"] or 1)))))
    d["artworks"] = n
    titles = [f.get(f"title_{i}", "") for i in range(1, n + 1)]
    d["card_keys"] = [f"card_{i + 1}" for i, t in enumerate(titles) if t]
    d["card_titles"] = [t for t in titles if t]
    d["series"] = f["is_series"] == "yes"
    d["work"] = f"the {f['series_name']} series" if d["series"] else _join([f"‘{t}’" for t in d["card_titles"]])
    d["work_email"] = f"the {f['series_name']} series" if d["series"] else _join(d["card_titles"])
    d["hook_names_ben"] = bool(f["beneficiary"] and f["beneficiary"].lower() in hook.lower())
    d["support"] = f", released in support of {f['beneficiary']}" if f["beneficiary"] and not d["hook_names_ben"] else ""
    d["work_intro"] = (f"{f['title_1']}, " if n == 1 and d["card_titles"] else "") + f["edition_phrase"]
    for key, at in (("launch", f["launch_at"]), ("close", f["closes_at"])):
        t = _when(at)
        d[f"{key}_date"] = f"{t.day} {t.strftime('%B')}" if t else "[date]"
        d[f"{key}_time"] = t.strftime("%H:%M UK time") if t else "[time]"
        d[f"{key}_day"] = t.strftime("%A") if t else "[day]"
    return d


def names_artist(text, facts):
    """Whether text names the artist by surname, as a word (namesArtist, 662)."""
    s = derived(facts)["surname"]
    return bool(s) and re.search(r"\b" + re.escape(s) + r"\b", text or "") is not None


# ------------------------------------------------------------------ the opener's frames (LEADS, 450)
def _collab(f):
    return f["collab_with"] or f["artist"]


LEADS = [
    {"name": "Delighted to announce", "head": lambda f: f"We're delighted to announce our {f['ordinal']} collaboration with {_collab(f)} – "},
    {"name": "Proud to present", "head": lambda f: f"We're proud to present our {f['ordinal']} collaboration with {_collab(f)} – "},
    {"name": "Honoured to announce", "head": lambda f: f"We're honoured to announce our {f['ordinal']} collaboration with {_collab(f)} – "},
    {"name": "Excited to unveil", "head": lambda f: f"We're excited to unveil our {f['ordinal']} collaboration with {_collab(f)} – "},
    {"name": "Over the moon", "head": lambda f: f"We are over the moon to announce our {f['ordinal']} collaboration with {_collab(f)} – "},
    {"name": "The work first", "head": lambda f: "We're delighted to present ", "tail": lambda f: f" by {f['artist']}"},
]


def opener_frame(facts, blocks=None, lead=0):
    """The house's frame for the opener, with its one opening for the writer's few words (openerFrame,
    470). A release that names what it supports fills that opening itself."""
    f, d = tidy(facts), derived(facts, blocks)
    L = LEADS[lead] if 0 <= lead < len(LEADS) else LEADS[0]
    tail = L["tail"](f) if "tail" in L else ""
    if d["support"]:
        return {"head": L["head"](f), "mid": d["work_intro"] + tail + ", ", "slot": d["support"].removeprefix(", "), "tail": "."}
    return {"head": L["head"](f), "mid": d["work_intro"], "slot": "", "tail": tail + "."}


def opener_framed(facts, blocks=None, lead=0):
    """The opener as the frame writes it, with the writer's qualifier in its opening (openerFramed, 481)."""
    b = blocks or {}
    fr = opener_frame(facts, b, lead)
    q = (b.get("qualifier") or "").strip()
    qualifier = f" {q}" if q and not derived(facts, b)["support"] else ""
    return fr["head"] + fr["mid"] + (fr["slot"] or qualifier) + fr["tail"]
