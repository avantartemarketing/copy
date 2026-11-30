"""Whose words are where in a rendered piece: the writer's (by slot), the details', or the house's.

The design greys the house's words and the details', shows the writer's in black, and marks what the
agent changed; the tweak rules need the same map, because voice and sense may touch only the writer's
words. Rather than trace text through Jinja, which loses track of it at every filter and join, this
aligns the finished piece against its sources:

- each of the writer's slots is found as runs of its words, in order, so a slot cut to its first
  sentence is still found, and a word a house filter put inside it ("our" before "printmakers") is
  left between two runs and marked as the house's;
- each detail's written forms (the artist's name, a title in quotes, "30 April", "14:00 UK time",
  "@handle") are found by search;
- what is left is the house's.

The tests check this against the templates themselves: blanking a slot and rendering again must
remove every word attributed to that slot.
"""
import re
from difflib import SequenceMatcher

import render
from validate import BOUNDED_KEYS

TOKEN = re.compile(r"[^\W_](?:[\w'’.-]*[^\W_])?|\S", re.U)
_QUOTES = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"'})
GAP = 4                      # house words allowed inside one writer's run before it counts as two runs


def _key(tok):
    return tok.translate(_QUOTES).lower()


def tokens(text):
    """The piece's words and marks, each as (start, end, key); the key ignores case and curly quotes."""
    return [(m.start(), m.end(), _key(m.group())) for m in TOKEN.finditer(text or "")]


# ------------------------------------------------------------------ the sources
def writer_slots(brief):
    """The writer's own words in a brief, by slot: the story (hook), the production line (making), the
    qualifier, the card lines, and the opener when it is a sentence rather than a menu choice; plus,
    in the sample briefs, the other free-text fields V1 treats as written by a person."""
    out = {}
    ctx = brief.get("context") or {}
    for k in ("hook", "making", "qualifier"):
        if (ctx.get(k) or "").strip():
            out[k] = ctx[k].strip()
    if " " in (ctx.get("opener") or "").strip():
        out["opener"] = ctx["opener"].strip()
    for i, a in enumerate(brief.get("artworks") or [], 1):
        if (a.get("card_line") or "").strip():
            out[f"card_{i}"] = a["card_line"].strip()

    def walk(node, path):
        if isinstance(node, dict):
            for k, v in node.items():
                if k in BOUNDED_KEYS and isinstance(v, str) and v.strip() and k not in ("hook", "making", "qualifier", "opener", "card_line", "artist_bio"):
                    out.setdefault(f"{path}{k}", v.strip())
                else:
                    walk(v, f"{path}{k}.")
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, f"{path}{i}.")
    walk(brief, "")
    return out


def detail_forms(brief):
    """Every form in which a detail can appear in the copy, longest first, as (name, text)."""
    rel, art, ed = brief.get("release") or {}, brief.get("artist") or {}, brief.get("edition") or {}
    forms = []

    def add(name, value):
        value = (str(value) if value is not None else "").strip()
        if value:
            forms.append((name, value))

    for k in ("name", "first_name", "surname", "collab_with", "partner", "quote"):
        add(f"artist.{k}", art.get(k))
    for k in ("handle", "x_handle"):
        if art.get(k):
            add(f"artist.{k}", "@" + art[k])
    if art.get("hashtag"):
        add("artist.hashtag", "#" + art["hashtag"])
    for i, a in enumerate(brief.get("artworks") or [], 1):
        add(f"title_{i}", a.get("title"))
        add(f"title_{i}", a.get("short_title"))
    for k in ("fundraiser", "link", "window", "early_access_code", "framing_code"):
        add(f"release.{k}", rel.get(k))
    if rel.get("beneficiary_handle"):
        add("release.beneficiary_handle", "@" + rel["beneficiary_handle"])
    if rel.get("framing_percent"):
        add("release.framing_percent", f"{rel['framing_percent']}%")
    for k, v in rel.items():
        if k.endswith("_at") and v:
            for f in (render.ukdate, render.uktime, render.weekday):
                try:
                    add(f"release.{k}", f(v))
                except Exception:
                    pass
    for k in ("unit",):
        add(f"edition.{k}", ed.get(k))
    try:
        add("edition.phrase", render.edition_phrase(ed))
    except Exception:
        pass
    for f in ed.get("features") or []:
        add("edition.feature", f)
    bio = ((brief.get("context") or {}).get("artist_bio") or "").strip()
    for para in re.split(r"\n\s*\n", bio):
        add("artist.bio", para)
    forms.sort(key=lambda x: -len(tokens(x[1])))
    return forms


# ------------------------------------------------------------------ the alignment
_PUNCT = re.compile(r"^\W+$", re.U)


def _groups(hay_keys, needle_keys):
    """Where a slot's words appear in a piece: runs of them, found in order and unbroken, with
    runs close together in both texts kept as one group (what lies between them is the house's).
    Up to three passes, so a slot used twice in a piece is found twice."""
    out, taken = [], [False] * len(hay_keys)
    min_len = 3 if len(needle_keys) >= 6 else len(needle_keys)
    for _ in range(3):
        masked = [k if not taken[i] else "\x00" for i, k in enumerate(hay_keys)]
        blocks = [b for b in SequenceMatcher(None, masked, needle_keys, autojunk=False).get_matching_blocks()
                  if b.size >= min_len]
        if not blocks:
            break
        cur = [blocks[0]]
        for b in blocks[1:]:
            prev = cur[-1]
            if b.a - (prev.a + prev.size) <= GAP and b.b - (prev.b + prev.size) <= GAP:
                cur.append(b)
            else:
                out.append(cur)
                cur = [b]
        out.append(cur)
        for b in blocks:
            for i in range(b.a, b.a + b.size):
                taken[i] = True
    return out


def label(text, writer, details):
    """Each token of `text` labelled 'writer:<slot>', 'detail:<name>' or 'house'.

    The details are found first, as exact forms. Then every slot proposes the groups where its words
    appear, and a group stands only if it is a real use of the slot rather than a phrase it happens
    to share with the house's text or a detail: it must run from where the slot starts at least to
    the end of its first sentence (templates use a slot whole or its first sentence) or cover most of
    it, and hold at least three words that no detail explains. Groups are then taken biggest first, so two slots that share a phrase can't take
    each other's words."""
    hay = tokens(text)
    keys = [k for _, _, k in hay]
    det = [None] * len(hay)
    for name, form in details:
        f = [k for _, _, k in tokens(form)]
        n = len(f)
        for i in range(len(keys) - n + 1) if n else ():
            if keys[i:i + n] == f and all(det[j] is None for j in range(i, i + n)):
                for j in range(i, i + n):
                    det[j] = name
    cands = []
    for slot, slot_text in writer.items():
        needle = [k for _, _, k in tokens(slot_text)]
        if not needle:
            continue
        words_in_slot = sum(1 for k in needle if not _PUNCT.match(k))
        first_end = next((i for i, k in enumerate(needle) if k in (".", "!", "?")), len(needle) - 1)
        for g in _groups(keys, needle):
            idx = [i for b in g for i in range(b.a, b.a + b.size)]
            own = [i for i in idx if det[i] is None and not _PUNCT.match(keys[i])]
            reach = g[-1].b + g[-1].size - 1             # the last of the slot's tokens the group covers
            anchored = (g[0].b <= 2 and reach >= first_end - 1) or len(idx) >= 0.6 * len(needle)
            if len(idx) >= min(5, len(needle)) and len(own) >= min(3, words_in_slot) and anchored:
                cands.append((len(idx), slot, g))
    labels = [None] * len(hay)
    for size, slot, g in sorted(cands, key=lambda c: -c[0]):
        free = [i for b in g for i in range(b.a, b.a + b.size) if labels[i] is None]
        if len(free) < min(5, size):
            continue
        for i in free:
            labels[i] = f"writer:{slot}"
        for b1, b2 in zip(g, g[1:]):                    # a word the house put inside the writer's run
            for i in range(b1.a + b1.size, b2.a):
                labels[i] = labels[i] or (f"detail:{det[i]}" if det[i] else "house")
    return hay, [lab or (f"detail:{det[i]}" if det[i] else "house") for i, lab in enumerate(labels)]


def segments(text, writer, details):
    """The piece as consecutive segments [{text, src}], which join back to exactly the piece. src is
    'writer:<slot>', 'detail:<name>' or 'house'; the space between two segments goes with the first."""
    hay, labels = label(text, writer, details)
    if not hay:
        return [{"text": text, "src": "house"}] if text else []
    out = []
    starts = [s for s, _, _ in hay]
    for i, (s, e, _) in enumerate(hay):
        end = starts[i + 1] if i + 1 < len(hay) else len(text)
        begin = 0 if i == 0 else s
        piece = text[begin:end]
        if out and out[-1]["src"] == labels[i]:
            out[-1]["text"] += piece
        else:
            out.append({"text": piece, "src": labels[i]})
    return out


def of_brief(text, brief):
    """Segments for a piece rendered from `brief`."""
    return segments(text, writer_slots(brief), detail_forms(brief))
