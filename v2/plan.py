"""The comms plan: Notion's rows, the shape each is written from, the rendered copy for it, and the
pieces the writer approves one by one.

Ported from tool/copy-generator.html (line numbers in brackets), so V2 places rows exactly as V1
does: a row's channel gives its family, its name gives its shape, and the shape names the rendered
item it gets. On top of V1, V2 asks when a row's name fits two shapes, groups rows that get the same
text into one piece approved once, and orders the pieces as they go out.
"""
import re

import concurrent.futures

from bridge import brief_from_state, split_set
from render import render
from validate import x_len

from . import agent as A
from . import details as D
from . import provenance as P
from . import rules as R
from . import tweaks as T


# ------------------------------------------------------------------ families and shapes (2296-2320)
def family(channel):
    """The family of a plan row's channel: the set its copy comes from, or "" for none (FAMILY)."""
    c = re.sub(r"\s+", " ", (channel or "").lower()).strip()
    if re.match(r"^ig (main|ins) · post", c):
        return "ig"
    if c == "twitter":
        return "twitter"
    if c == "aa email":
        return "email"
    if c == "artist ig · post":
        return "artist-ig"
    if c == "artist twitter":
        return "artist-twitter"
    if "broadcast" in c:
        return "broadcast"
    return ""


SOCIAL = [("coming soon", "Coming soon", ["coming soon"]), ("announce", "Announcement", ["announce"]),
          ("sustain", "Sustain: the making", ["sustain"]), ("sustain 2", "Sustain: the artist's words", ["sustain, the artist's words"]),
          ("live", "Now live", ["live"]), ("still time", "Still time", ["still time"]), ("last chance", "Last chance", ["last chance"])]


def _shape(key, fam, label, names):
    return {"key": key, "family": fam, "label": label, "names": names}


SHAPES = (
    [_shape("ig:" + k, "ig", lab, n) for k, lab, n in SOCIAL]
    + [_shape("twitter:" + k, "twitter", lab, n) for k, lab, n in SOCIAL if not k.startswith("sustain")]
    + [_shape("artist-ig:" + k, "artist-ig", lab, n) for k, lab, n in SOCIAL if k != "sustain 2"]
    + [_shape("artist-twitter:" + k, "artist-twitter", lab, n) for k, lab, n in SOCIAL if not k.startswith("sustain")]
    + [_shape("broadcast:announce", "broadcast", "Announcement, as a message", ["announce"]),
       _shape("broadcast:live", "broadcast", "Now live, as a message", ["live"]),
       _shape("broadcast:last chance", "broadcast", "Last chance, as a message", ["last chance"]),
       _shape("email:announce", "email", "Announcement", ["Announcement (TL Non-flow)", "Announcement (LE)"]),
       _shape("email:welcome", "email", "Welcome", ["Welcome (TL Flow)"]),
       _shape("email:insiders", "email", "Early access for Insiders", ["Early Access (TL Insiders), signed by the advisor", "Early Access (LE Insiders), signed by the advisor"]),
       _shape("email:early_tl", "email", "Early access (TL Flow)", ["Early Access (TL Flow)"]),
       _shape("email:early_pp", "email", "Early access for past collectors", ["Early access (TL Artist PP Non Flow)"]),
       _shape("email:early_le", "email", "Early or exclusive access (LE)", ["Early/Exclusive access (LE)"]),
       _shape("email:live", "email", "Now live", ["Now Live (TL Flow and Non-flow)"]),
       _shape("email:halfway", "email", "Halfway (48 hours)", ["Halfway (TL Flow)"]),
       _shape("email:five_days", "email", "5 days to go", ["5 days to go (TL Flow)"]),
       _shape("email:three_days", "email", "3 days to go", ["3 days to go (TL Flow)"]),
       _shape("email:last_chance", "email", "Last chance", ["Last chance (TL Flow)", "Last chance (LE)"]),
       _shape("email:survey_first", "email", "First-time collector survey", ["First-time collector survey (LE)"]),
       _shape("email:survey_non", "email", "Non-purchaser survey", ["Non-purchaser survey (LE)"]),
       _shape("email:preview", "email", "Monthly Preview paragraph", ["Monthly Preview, this release's paragraph"])]
)
BY_KEY = {s["key"]: s for s in SHAPES}

SOCIAL_GUESS = [(r"^(announcement|announce)\b", "announce"),
                (r"available now|launch post|launch \(collab\)|^launch$|^now live|^live$", "live"),
                (r"teaser|^tease|coming soon", "coming soon"),
                (r"draw reminder|halfway|still time|days to go|^reminder", "still time"),
                (r"^sustain( post| 1)?$", "sustain"), (r"^sustain 2$", "sustain 2"), (r"last chance", "last chance")]
EMAIL_GUESS = [(r"^welcome", "welcome"), (r"insiders", "insiders"), (r"artist pp", "early_pp"),
               (r"early/exclusive|^early access$", "early_le"), (r"^early access \(tl flow\)", "early_tl"),
               (r"^now live", "live"), (r"^halfway", "halfway"), (r"^5 days", "five_days"), (r"^3 days", "three_days"),
               (r"^last chance", "last_chance"), (r"first[- ]time collector|first time collectors", "survey_first"),
               (r"non-purchaser", "survey_non"), (r"monthly preview", "preview"),
               (r"^announcement( \((tl non-flow|le|artist & editions)\))?$", "announce")]
SET_OF = {"ig": ("ig-set", None), "twitter": ("twitter-set", None), "email": ("email-set", None),
          "artist-ig": ("artist-set", "post"), "artist-twitter": ("artist-set", "tweet"), "broadcast": ("broadcast-set", None)}


def _name(row):
    return re.sub(r"\s+", " ", (row.get("name") or "").strip().lower())


def guesses(row, rows, facts):
    """Every shape the row's channel and name fit, in V1's order of preference (guessShape, 2329). V1
    takes the first; V2 asks the writer when there is more than one."""
    fam = family(row.get("channel"))
    if not fam:
        return []
    n = _name(row)
    out = []
    for rx, suffix in (EMAIL_GUESS if fam == "email" else SOCIAL_GUESS):
        if re.search(rx, n):
            key = f"{fam}:{suffix}"
            # a second Sustain on the same channel is the artist's words, where there are any
            if suffix == "sustain" and f"{fam}:sustain 2" in BY_KEY and (D.tidy(facts)["quote"] or "").strip():
                earlier = [r for r in rows if r is not row and family(r.get("channel")) == fam and re.match(r"^sustain( post| 1)?$", _name(r))]
                if earlier and rows.index(earlier[0]) < rows.index(row):
                    key = f"{fam}:sustain 2"
            if key in BY_KEY and key not in out:
                out.append(key)
    return out


def visible(rows, show_all=False):
    """The rows the plan writes for: not the scheduling rows, and where the plan marks rows "Needs
    copy", only those (visibleRows, 2345)."""
    rows = [r for r in rows if not re.search(r"scheduling", r.get("channel") or "", re.I)]
    if show_all or not any(r.get("needs_copy") is not None for r in rows):
        return rows
    return [r for r in rows if r.get("needs_copy")]


def shape_of(row, rows, facts, by_hand=None):
    """The shape a row is written from: the writer's choice if they made one ("" for by hand), else
    V1's guess (rowShape, 2343)."""
    if by_hand and row["id"] in by_hand:
        return by_hand[row["id"]]
    g = guesses(row, rows, facts)
    return g[0] if g else ""


def plan_dates(rows, facts, by_hand=None, show_all=False):
    """The plan's Live Date for each phase, by kind of channel, for the templates' schedule (planDates, 2375)."""
    rows = visible(rows, show_all)
    social, email = {}, {}
    soc = {"coming soon": "coming_soon_at", "announce": "announce_at", "sustain": "sustain_at", "sustain 2": "sustain2_at",
           "still time": "halfway_at", "last chance": "last_chance_at"}
    em = {"announce": "announce_at", "preview": "preview_at", "insiders": "early_access_at", "early_tl": "early_access_at",
          "early_le": "early_access_at", "halfway": "halfway_at", "five_days": "five_days_at", "three_days": "three_days_at",
          "last_chance": "last_chance_at"}

    def pick(fam, table, into, prefer):
        cand = [r for r in rows if family(r.get("channel")) == fam and r.get("live_date")]
        cand.sort(key=lambda r: 0 if re.search(prefer, r.get("channel") or "", re.I) else 1)
        for r in cand:
            key = shape_of(r, rows, facts, by_hand)
            field = table.get(key.split(":", 1)[1] if ":" in key else "")
            if field and field not in into:
                into[field] = r["live_date"]
    pick("ig", soc, social, r"main")
    pick("twitter", soc, social, r".")
    pick("email", em, email, r".")
    return {"social": social, "email": email}


# ------------------------------------------------------------------ the rendered items
def _nkey(n):
    """A name as V1 matches items by it (nkey, 1587)."""
    k = re.sub(r"\s+", " ", re.sub(r"[,·]", " ", re.sub(r" non flow\)", ")", re.sub(r"\b(tl|le) ", "", (n or "").lower())))).strip()
    return {"announcement": "announce", "now live": "live", "sustain the making": "sustain"}.get(k, k)


def _nkeys(n):
    return [_nkey(n)] + [_nkey(p) for p in (n or "").split(" · ")]


def rendered(state):
    """Every rendered item V1's templates make for a release, by family: {family: [{name, send, text}]}.
    `state` is in the shape V1's page sends (facts, blocks, page, dates, opener)."""
    brief = brief_from_state(state)
    sets = {}
    for name in brief["outputs"]:
        sets[name] = split_set(name, render(brief, name))
    out = {}
    for fam, (setname, kind) in SET_OF.items():
        out[fam] = [i for i in sets.get(setname, []) if kind is None or i.get("kind") == kind]
    return out


def item_for(key, items):
    """The rendered item a shape stands for, or None where the templates don't make it for this
    release, a draw's "not used" placeholder included (itemFor, 2352)."""
    sh = BY_KEY.get(key)
    if not sh:
        return None
    want = [_nkey(n) for n in sh["names"]]
    x = next((x for x in items.get(sh["family"], []) if any(k in want for k in _nkeys(x["name"]))), None)
    return x if x and not x["text"].startswith("—") else None


# ------------------------------------------------------------------ keep or replace (2319-2323)
# JavaScript's white space, which its trim() and \s use: Python's strip() differs (it keeps U+FEFF
# and takes \x1c-\x1f and \x85), and the marks in V1's drafts were made with JavaScript's.
JS_WS = "\t\n\v\f\r                  　﻿"


def norm_text(t):
    """Text as V1 compares it: CRLF to LF, each line's trailing white space gone, then trimmed (normText)."""
    return "\n".join(line.rstrip(JS_WS) for line in (t or "").replace("\r\n", "\n").split("\n")).strip(JS_WS)


def hash_text(t):
    """V1's short mark of a text, bit for bit (hashText): 32-bit FNV-1a over its code points, "h" and
    base 36."""
    h = 2166136261
    for ch in norm_text(t):
        h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF
    digits, out = "0123456789abcdefghijklmnopqrstuvwxyz", ""
    while True:
        h, r = divmod(h, 36)
        out = digits[r] + out
        if not h:
            break
    return "h" + out


def tool_wrote(row, wrote):
    """Whether the copy in a row is the tool's own, by the mark V1 or V2 left when it wrote it."""
    w = (wrote or {}).get(row["id"])
    return bool(w) and (w == hash_text(row.get("copy")) or w == norm_text(row.get("copy")))


def keep_of(row, keep=None, wrote=None):
    """Whether a row's copy stays: a row with copy keeps it unless the tool wrote it, or the writer
    said otherwise (keepOf)."""
    if not row.get("has_copy"):
        return False
    choice = (keep or {}).get(row["id"])
    return choice if isinstance(choice, bool) else not tool_wrote(row, wrote)


def row_same(row, text):
    """Whether the row already holds this text (rowSame)."""
    return bool(text) and bool(row.get("copy")) and norm_text(row["copy"]) == norm_text(text)


# ------------------------------------------------------------------ placing rows, and the pieces
def place(rows, state, by_hand=None, show_all=False, placing=None):
    """Each visible row with what the plan does with it:
    placed   - a shape, and the rendered item for it;
    question - its name fits several shapes, and the writer chooses (`choices`);
    unused   - its shape is one the templates don't make for this release (a draw has no Now Live);
    yours    - no shape for its channel or name: the writer writes it in Notion."""
    facts = state.get("facts") or {}
    items = rendered(state)
    rows = visible(rows, show_all)
    out = []
    from .lessons import placed_by_lesson
    for row in rows:
        chosen = (by_hand or {}).get(row["id"])
        learned = placed_by_lesson(row, placing or {}) if chosen is None else None
        if learned in BY_KEY:
            chosen = learned                             # a shared lesson places it, as a person once did
        g = guesses(row, rows, facts) if chosen is None else ([chosen] if chosen else [])
        with_item = [k for k in g if item_for(k, items)]
        p = {"row": row, "key": "", "status": "yours", "text": "", "item": None, "choices": [],
             "by_hand": chosen is not None and not learned, "by_lesson": bool(learned)}
        if len(with_item) > 1:
            p.update(status="question", choices=with_item)
        elif with_item:
            it = item_for(with_item[0], items)
            p.update(key=with_item[0], status="placed", item={"name": it["name"], "send": it["send"]}, text=it["text"])
        elif g:
            p.update(key=g[0], status="unused")
        out.append(p)
    return out


def pieces(placements):
    """The pieces the writer approves: placed rows that get the same text from the same shape are
    one piece, approved once and written to each of its rows. In the order they go out: by the
    earliest Live Date among a piece's rows, then the plan's own order."""
    groups, order = {}, []
    for i, p in enumerate(placements):
        if p["status"] != "placed":
            continue
        k = (p["key"], p["text"])
        if k not in groups:
            groups[k] = {"key": p["key"], "text": p["text"], "item": p["item"], "rows": [], "first": i}
            order.append(k)
        groups[k]["rows"].append(p["row"])
    out = [groups[k] for k in order]
    out.sort(key=lambda g: (min((r.get("live_date") or "9999") for r in g["rows"]), g["first"]))
    for n, g in enumerate(out, 1):
        g["n"] = n
        g["id"] = "p-" + hash_text(g["key"] + "\n" + "\n".join(sorted(r["id"] for r in g["rows"])))[1:]
    return out


# ------------------------------------------------------------------ the agent's proposals
ARTIST = ("artist-ig", "artist-twitter")
TWEETS = ("twitter", "artist-twitter")


def needs_voice(state):
    """Whether the artist's own channels need the story in the first person: it names the artist,
    and the details say the artist posts in the first person (needVoice, 1660)."""
    f, hook = D.tidy(state.get("facts")), ((state.get("blocks") or {}).get("hook") or "").strip()
    return bool(hook) and not f["artist_voice"].startswith("third") and D.names_artist(hook, f)


def _kind(fam):
    return {"twitter": "tweet", "artist-twitter": "tweet", "email": "email", "ig": "caption", "artist-ig": "caption"}.get(fam, "")


def propose(pieces, state, claude, sources, lessons=(), parallel=True, memo=None):
    """Each piece's proposed text: the templates' text with the agent's changes, and a record of each
    change ({kind, before, after, why}). The changes, in order:
    voice   - on the artist's own channels, the story in the first person (one call for all of them);
    rewrite - a tweet over X's limit, written again short (one call each, run side by side);
    repetition and sense - found by rule, never on a rewritten tweet.
    A rewrite whose every draft breaks a rule leaves the piece over the limit with its findings, for
    the writer.
    Claude's own errors (refused, cut off, unreachable) are recorded on the piece, not raised.

    `memo` keeps Claude's answers between runs ({"voiced": {for, text}, "rewrites": {piece id: {for,
    text, length, target}}}) and is updated in place: an answer whose source is unchanged is used
    again without a call, and an approved rewrite whose tweet changed is kept if it still meets the
    checklist (V1's carry, 1780), else written again with the old one to keep wording from."""
    memo = memo if memo is not None else {}
    memo.setdefault("rewrites", {})
    facts, blocks = state.get("facts") or {}, state.get("blocks") or {}
    brief = brief_from_state(state)
    hook = (blocks.get("hook") or "").strip()
    out = [dict(p, template=p["text"], proposed=p["text"], changes=[], waiting=None) for p in pieces]
    fam_of = {p["id"]: BY_KEY[p["key"]]["family"] for p in out}
    voiced = None
    if needs_voice(state) and any(fam_of[p["id"]] in ARTIST and hook in p["text"] for p in out):
        known = memo.get("voiced") or {}
        if known.get("for") == hash_text(hook) and known.get("text"):
            voiced, failed = known["text"], None
        else:
            try:
                v = A.voice(claude, hook, facts, sources, lessons)
                voiced = v["text"]
                failed = None if voiced else v["findings"]
            except Exception as e:              # claude.ClaudeError, kept on the pieces it touches
                failed = [R.finding("claude", str(e))]
            if voiced:
                memo["voiced"] = {"for": hash_text(hook), "text": voiced}
        for p in out:
            if fam_of[p["id"]] in ARTIST and hook in p["proposed"]:
                if voiced:
                    p["proposed"] = p["proposed"].replace(hook, voiced, 1)
                    p["changes"].append({"kind": "voice", "before": hook, "after": voiced,
                                         "why": "The artist's own channel, so the story is in the first person."})
                else:
                    p["waiting"] = {"kind": "voice", "findings": failed}
    jobs, results = [], []
    for p in out:
        if fam_of[p["id"]] not in TWEETS or x_len(p["proposed"]) <= R.X_LIMIT:
            continue
        known = memo["rewrites"].get(p["id"]) or {}
        artist = fam_of[p["id"]] == "artist-twitter"
        if known.get("text") and known.get("for") == hash_text(p["proposed"]):
            results.append((p, dict(known, tweet=known["text"]), None))
        elif known.get("text") and known.get("approved") and not R.blocking(
                R.check_rewrite(known["text"], facts, blocks, p["proposed"], sources, artist)):
            known.update(**{"for": hash_text(p["proposed"])})
            results.append((p, dict(known, tweet=known["text"]), None))    # carried: it still says it all
        else:
            p["_last"] = known.get("text") if known.get("approved") else None
            jobs.append(p)

    def rewrite(p):
        try:
            return p, A.rewrite_tweet(claude, p["proposed"], facts, blocks, sources, fam_of[p["id"]] == "artist-twitter",
                                      last=p.pop("_last", None), lessons=lessons), None
        except Exception as e:
            return p, None, str(e)
    if parallel and len(jobs) > 1:
        with concurrent.futures.ThreadPoolExecutor(min(8, len(jobs))) as pool:
            results += list(pool.map(rewrite, jobs))
    else:
        results += [rewrite(p) for p in jobs]
    for p, r, err in results:
        if r and r["tweet"]:
            memo["rewrites"][p["id"]] = dict(memo["rewrites"].get(p["id"]) or {}, **{
                "for": hash_text(p["proposed"]), "text": r["tweet"], "length": r["length"], "target": r["target"]})
            p["changes"].append({"kind": "rewrite", "before": p["proposed"], "after": r["tweet"], "length": r["length"],
                                 "target": r["target"], "why": f"The templates make this tweet {x_len(p['proposed'])}, too long for X."})
            p["proposed"] = r["tweet"]
        else:
            p["waiting"] = {"kind": "rewrite", "findings": (r or {}).get("findings") or [R.finding("claude", err or "No rewrite.")],
                            "drafts": (r or {}).get("drafts") or []}
    writer = dict(P.writer_slots(brief), **({"hook_voiced": voiced} if voiced else {}))
    details = P.detail_forms(brief)
    for p in out:
        if any(c["kind"] == "rewrite" for c in p["changes"]):
            continue
        for _ in range(3):
            segs = P.segments(p["proposed"], writer, details)
            found = T.find(p["proposed"], segs, facts, sources, _kind(fam_of[p["id"]]))
            if not found:
                break
            t = found[0]
            p["changes"].append({"kind": t["kind"], "before": p["proposed"], "after": t["after"], "why": t["why"]})
            p["proposed"] = t["after"]
    return out
