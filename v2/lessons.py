"""The lessons every writer shares: what the agent has learned from the reasons writers gave for
their edits, or from a person adding one by hand.

A lesson is a dict:
    id, text        - the lesson, in the writer's words or reworded by them
    kind            - "writing" (a note for the prompts) or "placing" (a row's name and its shape)
    reach           - "release", "artist" or "every"; a new lesson starts at "artist"
    artist          - the artist it came from, for reach "artist"
    release         - the campaign it came from, for reach "release"
    mechanic        - "", "timed" or "draw": the releases it applies to ("" for all)
    row_kind        - "" for all, or a family of rows ("twitter", "email", "artist-ig"…)
    source          - the edit and its reason, or "Added by hand"
    added_by, in_use, used
    channel, name, shape - for a placing lesson: the row it places and the shape it places it as

Writing lessons reach Claude as notes that can never loosen a check: the rules run regardless.
"""
import re

REACHES = ("release", "artist", "every")


def new(text, *, kind="writing", reach="artist", artist="", release="", mechanic="", row_kind="", source="",
        added_by="", channel="", name="", shape=""):
    if reach not in REACHES:
        raise ValueError(f"reach must be one of {REACHES}")
    return {"text": text.strip(), "kind": kind, "reach": reach, "artist": artist, "release": release,
            "mechanic": mechanic, "row_kind": row_kind, "source": source, "added_by": added_by, "in_use": True,
            "used": 0, "channel": channel, "name": name, "shape": shape}


def _same(a, b):
    return re.sub(r"\s+", " ", (a or "").strip().lower()) == re.sub(r"\s+", " ", (b or "").strip().lower())


def applies(lesson, *, artist="", release="", mechanic="", row_kind=""):
    """Whether a lesson in use reaches this release, and this kind of row."""
    if not lesson.get("in_use", True):
        return False
    reach = lesson.get("reach", "artist")
    if reach == "release" and lesson.get("release") != release:
        return False
    if reach == "artist" and not _same(lesson.get("artist"), artist):
        return False
    if lesson.get("mechanic") and mechanic and lesson["mechanic"] != mechanic:
        return False
    if lesson.get("row_kind") and row_kind and lesson["row_kind"] != row_kind:
        return False
    return True


def notes(lessons, **where):
    """The writing lessons that apply, as notes for a prompt."""
    return [x["text"] for x in lessons if x.get("kind", "writing") == "writing" and applies(x, **where)]


def placements(lessons, **where):
    """The placing lessons that apply, as {(channel, name): shape}, matched on both, ignoring case and spaces."""
    out = {}
    for x in lessons:
        if x.get("kind") == "placing" and applies(x, **where) and x.get("shape"):
            out[(_key(x.get("channel")), _key(x.get("name")))] = x["shape"]
    return out


def _key(s):
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def placed_by_lesson(row, table):
    return table.get((_key(row.get("channel")), _key(row.get("name"))))


# ------------------------------------------------------------------ as Notion keeps them
def _text(v):
    return {"rich_text": [{"type": "text", "text": {"content": (v or "")[:2000]}}]}


def _plain(p):
    t = p.get("type")
    if t in ("title", "rich_text"):
        return "".join(x.get("plain_text", "") for x in p.get(t) or [])
    if t == "select":
        return (p.get("select") or {}).get("name", "") or ""
    if t == "checkbox":
        return bool(p.get("checkbox"))
    if t == "number":
        return p.get("number") or 0
    return ""


def to_properties(x):
    """A lesson as the lessons database's properties."""
    return {
        "Lesson": {"title": [{"type": "text", "text": {"content": x["text"][:2000]}}]},
        "Kind": {"select": {"name": x.get("kind", "writing")}},
        "Reach": {"select": {"name": x.get("reach", "artist")}},
        "Artist": _text(x.get("artist")), "Release": _text(x.get("release")),
        "Mechanic": _text(x.get("mechanic")), "Row kind": _text(x.get("row_kind")),
        "Source": _text(x.get("source")), "Added by": _text(x.get("added_by")),
        "In use": {"checkbox": bool(x.get("in_use", True))}, "Used": {"number": int(x.get("used", 0))},
        "Channel": _text(x.get("channel")), "Row name": _text(x.get("name")), "Shape": _text(x.get("shape")),
    }


def from_page(page):
    p = page.get("properties") or {}
    g = lambda k, d="": _plain(p[k]) if k in p else d
    return {"id": page.get("id"), "text": g("Lesson"), "kind": g("Kind") or "writing", "reach": g("Reach") or "artist",
            "artist": g("Artist"), "release": g("Release"), "mechanic": g("Mechanic"), "row_kind": g("Row kind"),
            "source": g("Source"), "added_by": g("Added by"), "in_use": g("In use", True), "used": g("Used", 0),
            "channel": g("Channel"), "name": g("Row name"), "shape": g("Shape")}
