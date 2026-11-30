"""The tweaks found by rule rather than by Claude: repetition and sense.

Each detector proposes changes to one rendered piece, and a proposal is kept only if it passes
rules.check_tweak, so the detectors may be generous and the rules stay the judge.

- Repetition: a sentence said twice in one piece loses its second saying; a clause already said
  earlier in the piece loses its second saying; a title that opens a sentence straight after a
  sentence naming it becomes "It".
- Sense: a paragraph of the writer's that opens on a pointing word ("It", "This", "These", "They")
  where nothing before it in the piece names what it points to gets the name back: the title for
  one work, and "The" before a noun ("This print" becomes "The print").
The voice tweak needs Claude (agent.voice) and is checked by the same rules.
"""
import re

from . import details as D
from . import rules as R
from .provenance import TOKEN

_SENTENCE = re.compile(r"[^.!?\n]+[.!?]?", re.U)


_NOT_PROSE = re.compile(r"^\s*(?:(?:Subject|Preview|Kicker|Headline|CTA|Card|Quote):|·|\[)")


def _sentences(text):
    """(start, end) of each sentence of prose, a line break ending one too. An email's labelled lines
    (Subject, Preview, Card…) and its bullet lists are fields and lists, not prose, and are left out."""
    out, pos = [], 0
    for line in text.splitlines(keepends=True):
        if not _NOT_PROSE.match(line):
            out += [(pos + m.start(), pos + m.end()) for m in _SENTENCE.finditer(line) if m.group().strip()]
        pos += len(line)
    return out


def _prose_before(text, at):
    """The prose of text before position `at`, as one normalised string."""
    return " ".join(_norm(text[s:min(e, at)]) for s, e in _sentences(text) if s < at)


def _norm(s):
    return re.sub(r"\s+", " ", s.strip().lower().replace("’", "'"))


def _clauses(text, start, end):
    """(start, end) of each comma-separated clause inside a sentence, with its leading comma; a comma
    inside brackets or quotation marks doesn't end a clause."""
    out, pos, depth = [], start, 0
    for i in range(start, end):
        c = text[i]
        if c in "(“‘":
            depth += 1
        elif c in ")”’" and depth and not (c == "’" and i + 1 < end and text[i + 1].isalpha()):
            depth -= 1
        elif c == "," and depth == 0:
            out.append((pos, i))
            pos = i
    out.append((pos, end))
    return out


def _cut(text, s, e):
    """text with [s, e) taken out, and the space or blank line it leaves tidied."""
    out = text[:s] + text[e:]
    out = re.sub(r"[ \t]+\n", "\n", out)
    out = re.sub(r"\n{3,}", "\n\n", out)
    out = re.sub(r"(?<=\S)  +(?=\S)", " ", out)
    return out.strip("\n ") if not text.startswith(("\n", " ")) else out


def repetition(text):
    """Candidate repetition tweaks for one piece, as [(after, why)]: a sentence said twice loses its
    second saying, and a clause said earlier in the piece loses its later one."""
    out, seen = [], set()
    sents = _sentences(text)
    for s, e in sents:
        key = _norm(text[s:e])
        if len(key.split()) >= 4 and key in seen:
            out.append((_cut(text, s, e), f"“{text[s:e].strip()}” is said twice; the second is dropped"))
        seen.add(key)
    for s, e in sents:
        for cs, ce in _clauses(text, s, e)[1:]:                  # never a sentence's first clause
            span = text[cs:ce]
            if span.rstrip().endswith((".", "!", "?")):
                ce = cs + len(span.rstrip()) - 1                 # the full stop stays
            clause = text[cs:ce].lstrip(",").strip()
            if len(clause.split()) >= 4 and _norm(clause) in _prose_before(text, s):
                out.append((_cut(text, cs, ce), f"“{clause}” was said earlier in the piece; the second saying is dropped"))
    return out


def repeated_titles(text, facts):
    """A title that opens a sentence right after a sentence naming it, as "It"."""
    out = []
    titles = D.derived(facts)["card_titles"]
    sents = _sentences(text)
    for (ps, pe), (s, e) in zip(sents, sents[1:]):
        body = text[s:e].lstrip()
        lead = s + (len(text[s:e]) - len(body))
        for t in titles:
            for form in (f"‘{t}’", t):
                if body.startswith(form + " ") and t.lower() in text[ps:pe].lower() and "\n\n" not in text[pe:lead]:
                    out.append((text[:lead] + "It" + text[lead + len(form):], f"“{t}” was named in the sentence before; “It” takes its place"))
    return out


POINTERS = ("It", "This", "These", "They")


def _before_it(text, at):
    """What a sentence starting at `at` leans on: the rest of its paragraph before it, or, at the
    start of a paragraph, the paragraph before."""
    head = text[:at]
    if not head.strip():
        return ""
    if head.rstrip(" ").endswith("\n"):
        paras = [p for p in re.split(r"\n\s*\n", head) if p.strip()]
        return paras[-1] if paras else ""
    return re.split(r"\n\s*\n", head)[-1]


def sense(text, segments, facts):
    """Candidate sense tweaks: a sentence of the writer's that opens on a pointing word when what it
    leans on (the paragraph before, or its own paragraph so far) doesn't name the work."""
    f, d = D.tidy(facts), D.derived(facts)
    names = [t.lower() for t in d["card_titles"]] + ([f["series_name"].lower()] if d["series"] and f["series_name"] else [])
    out, pos = [], 0
    for seg in segments:
        seg_start = pos
        pos += len(seg["text"])
        if not seg["src"].startswith("writer"):
            continue
        for m in re.finditer(r"(?:^|(?<=[.!?]\s)|(?<=\n))(It|This|These|They)\b", seg["text"]):
            at = seg_start + m.start(1)
            if at and not re.search(r"(^|[.!?]\s+|\n\s*)$", text[:at]):
                continue                                   # not the start of a sentence
            if any(n in _before_it(text, at).lower() for n in names):
                continue                                   # what it points to is right there
            word, rest = m.group(1), text[at + len(m.group(1)):]
            nxt = TOKEN.match(rest.lstrip())
            if word in ("This", "These") and nxt and nxt.group().lower() in ("print", "prints", "edition", "work", "works", "series", "image", "piece", "pieces"):
                replacement = "The"
            elif len(d["card_titles"]) == 1 and not d["series"]:
                replacement = d["card_titles"][0]
            else:
                continue
            out.append((text[:at] + replacement + text[at + len(word):], f"“{word}” opens a sentence that no longer follows what it pointed to"))
    return out


def find(text, segments, facts, sources, kind=""):
    """The first rule-found tweak of each kind that passes the rules, as [{kind, after, why}], each
    against `text` as it stands. Apply one, then look again: two may touch the same words."""
    found = []
    for tweak_kind, cands in (("repetition", repetition(text) + repeated_titles(text, facts)),
                              ("sense", sense(text, segments, facts))):
        for after, why in cands:
            if after != text and not R.check_tweak(tweak_kind, text, after, segments, facts, sources, kind):
                found.append({"kind": tweak_kind, "after": after, "why": why})
                break
    return found
