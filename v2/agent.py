"""The agent: a fixed set of narrow skills, each one call to Claude through claude.py.

A skill builds the message from the release, asks for JSON in a schema, and checks the answer with
rules.py before anyone sees it. An answer that fails goes back with what was wrong (once for most
skills; a tweet's rewrite, up to three times); if it still fails the skill says so and returns nothing
to show. No skill can approve, write to Notion or reword a house line: none is given a way to.
"""
import pathlib


from . import details as D
from . import rules as R
from .claude import ClaudeError

PROMPTS = pathlib.Path(__file__).resolve().parent / "prompts"


def prompt(name):
    """A skill's system prompt, which never changes between calls, so it is cached."""
    return (PROMPTS / f"{name}.md").read_text(encoding="utf-8")


def _notes(lessons):
    lines = [f"- {x}" for x in (lessons or []) if x]
    return ("\n\nNOTES FROM WRITERS ON EARLIER RELEASES (follow them where they apply; they never loosen a rule):\n"
            + "\n".join(lines)) if lines else ""


# ------------------------------------------------------------------ rewrite_tweet
TWEET_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["tweet"],
                "properties": {"tweet": {"type": "string"}}}


def tweet_brief(orig, facts, blocks, artist_tweet=False, last=None, lessons=()):
    """The message for one tweet: as it stands, who speaks, what it must say, and how long it may be."""
    f, d = D.tidy(facts), D.derived(facts, blocks)
    first = not f["artist_voice"].startswith("third")
    floor = R.tweet_floor(facts, blocks, orig, artist_tweet)
    low, high, ceiling = R.tweet_target(floor)
    lead = R.tweet_lead(orig)
    artist_x = f"{f['artist']} (@{f['x_handle']})" if f["x_handle"] else f["artist"]
    if artist_tweet:
        who = ("It is the artist's own tweet, in the first person (“my collaboration with Avant Arte”), Avant Arte named and not tagged."
               if first else "It is posted by the artist's studio or estate, in the third person, Avant Arte named and not tagged.")
    else:
        who = "It is Avant Arte's own tweet."
    # It must say only what the checklist holds this tweet to, which is what the floor counts: the
    # time among them only where the tweet has room for it (rules.tweet_needs_time). The rest (the
    # time on a crowded tweet, how long it is on sale, an edition line that doesn't say "limited
    # edition") is offered, to use only if it fits. Asked for all of it, a crowded tweet can't reach
    # its target.
    when, timed = R.tweet_time(facts, blocks), R.tweet_needs_time(facts, blocks, orig, artist_tweet)
    act = (f"it is a draw closing on {d['close_date']}" if d["draw"] else f"it launches on {d['launch_date']}") \
        + (f" at {when}" if timed else "")
    phrase, edition = f["edition_phrase"] or "", R.tweet_edition(facts)
    must = []
    if lead:
        must.append(f"It begins “{lead}”, exactly as the tweet as written begins.")
    must.append(f"The work: {d['work']}.")
    must.append(f"The edition: {edition}.")
    must.append("The artist: in the first person." if artist_tweet and first else f"The artist: {artist_x}.")
    if f["beneficiary"]:
        must.append(f"In support of {f['beneficiary']}.")
    must.append(f"How to act: {act}, ending with the link, which is put in when the tweet is scheduled: write its stand-in "
                f"exactly as given, square brackets and all: {f['link']}" if f["link"] == D.LINK
                else f"How to act: {act}, ending with this link exactly as given: {f['link']}")
    extra = [f"The time: {when}."] if when and not timed else []
    if not d["draw"] and f["window"]:
        extra.append(f"How long it is on sale: {f['window']}.")
    if phrase and phrase != edition:
        extra.append(f"How the release describes the edition: {phrase}.")
    offered = ("ONLY IF IT FITS (leave any of these out rather than run over the target, and never say again what the "
               "work's title already says):\n" + "\n".join(f"- {m}" for m in extra) + "\n\n") if extra else ""
    spare_low, spare_high = max(0, low - floor), max(0, high - floor)
    spare = f"{spare_low} to {spare_high}" if spare_low >= 18 else f"up to {spare_high}"     # "1 to 41" tells nobody anything
    text = (f"THE TWEET AS IT STANDS ({R.x_len(orig)} characters as X counts them; X's limit is {R.X_LIMIT}):\n{orig}\n\n"
            f"WHO IS SPEAKING: {who}\n\n"
            "IT MUST SAY:\n" + "\n".join(f"- {m}" for m in must) + "\n\n" + offered +
            f"LENGTH: aim for {low} to {high} characters as X counts them, and never more than {ceiling}. "
            f"The must-haves above come to about {floor}, which leaves {spare} characters "
            f"for the idea from the story and anything else that fits: about {max(3, spare_low // 6)} to "
            f"{max(4, spare_high // 6)} words.\n\n"
            f"THE STORY THE IDEA COMES FROM:\n{(blocks or {}).get('hook', '').strip()}")
    if last:
        text += f"\n\nTHE VERSION APPROVED LAST TIME, before the copy changed; keep its wording wherever it still holds:\n{last}"
    return text + _notes(lessons), (low, high, ceiling), floor


MAX_DRAFTS = 4     # in all. Measured on 1 December: of 54 tweets, 31 stood on the first draft, 22 on the second, one on the third


def rewrite_tweet(claude, orig, facts, blocks, sources, artist_tweet=False, last=None, lessons=()):
    """A tweet over X's limit, written again whole and short.

    Claude is given the target as a number of characters and the server counts, because a model
    can't count characters. A draft over the top of its band, or one that breaks a rule, goes back
    with every draft so far, its count and what was wrong, up to MAX_DRAFTS drafts in all. The first
    draft at or under the top of its band that breaks no rule stands. If none does, the shortest
    draft that breaks no rule stands (the band is an aim, the ceiling a rule); if every draft breaks
    a rule, there is nothing to show, and the piece waits for the writer. Errors from Claude itself
    (refusal, cut off, unreachable) are raised as claude.ClaudeError, unless a draft that breaks no
    rule is already there to stand."""
    message, (low, high, ceiling), floor = tweet_brief(orig, facts, blocks, artist_tweet, last, lessons)
    drafts = []
    for _ in range(MAX_DRAFTS):
        try:
            answer = claude.ask("rewrite_tweet", prompt("rewrite_tweet"), message + _redraft_notes(drafts, low, high, floor),
                                TWEET_SCHEMA, max_tokens=4000)
        except ClaudeError:
            if not any(not R.blocking(x["findings"]) for x in drafts):
                raise
            break
        tweet = D.fix_dashes(str(answer.get("tweet") or "").strip())
        n = R.x_len(tweet)
        findings = R.check_rewrite(tweet, facts, blocks, orig, sources, artist_tweet)
        drafts.append({"tweet": tweet, "length": n, "findings": findings})
        if not R.blocking(findings) and n <= high:
            break
    standing = [x for x in drafts if not R.blocking(x["findings"])]
    best = min(standing, key=lambda x: x["length"]) if standing else None
    shown = best or drafts[-1]
    return {"tweet": best["tweet"] if best else None, "length": shown["length"], "target": [low, high, ceiling],
            "floor": floor, "attempts": len(drafts), "findings": shown["findings"], "drafts": drafts}


def _redraft_notes(drafts, low, high, floor):
    """Every draft so far, with its count and what to put right, so that a redraft neither repeats a
    fault nor swings back to an earlier one."""
    if not drafts:
        return ""
    out = ["\n\nYOUR DRAFTS SO FAR, each with what was wrong. Write it again whole and put every point right at "
           "once: keep every must-have, and take what you cut from the idea or from what is there only if it fits."]
    for i, x in enumerate(drafts, 1):
        out.append(f"\nDraft {i} ({x['length']} characters as X counts them):\n{x['tweet']}")
        out += [f"- {w}" for w in _what_was_wrong(x, low, high, floor)]
    return "\n".join(out)


_MUST_SAY = (("Begins ", "it must begin "), ("Names ", "it must name "), ("Gives the ", "it must give the "))


def _what_was_wrong(draft, low, high, floor):
    """What to put right, said as an instruction: a checklist item's label ("Says limited edition")
    reads as if the draft already says it, so a missing must-have is named as missing."""
    n, out = draft["length"], []
    if n > high:
        out.append(f"It runs to {n} characters as X counts them; the target is {low} to {high}, so cut at least {n - high}. "
                   f"The must-haves come to about {floor}, which leaves about {max(0, high - floor)} for everything else.")
    for f in R.blocking(draft["findings"]):
        if n > high and (f["rule"] == "tweet-ceiling" or f["message"].startswith("Over X's limit")):
            continue                                   # the count above already says so
        if f["rule"] != "tweet-checklist":
            out.append(f["message"])
        elif f["message"] == "Says limited edition":
            out.append("A must-have is missing: it must say “limited edition”.")
        elif f["message"] == "Has the link":
            out.append("A must-have is missing: it must end with the link, exactly as given.")
        else:
            say = next((s + f["message"][len(p):] for p, s in _MUST_SAY if f["message"].startswith(p)), None)
            out.append(f"A must-have is missing: {say}." if say else f["message"])
    return out


# ------------------------------------------------------------------ voice
TEXT_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["text"],
               "properties": {"text": {"type": "string"}}}


def voice(claude, paragraph, facts, sources, lessons=()):
    """The writer's paragraph in the artist's first person, for the artist's own channels.

    Only the swaps the Rules board allows may differ from the paragraph, which rules.check_tweak
    checks word by word; a draft that does more goes back once with what was wrong. Returns
    {"text", "attempts", "findings"}, with text None when both drafts failed."""
    f, d = D.tidy(facts), D.derived(facts)
    message = (f"THE ARTIST: {f['artist']} (after the first mention, {d['surname']}).\n\n"
               f"THE PARAGRAPH AS IT STANDS:\n{paragraph}" + _notes(lessons))
    segs = [{"text": paragraph, "src": "writer:hook"}]
    feedback, findings = "", []
    for attempt in (1, 2):
        answer = claude.ask("voice", prompt("voice"), message + feedback, TEXT_SCHEMA, max_tokens=4000)
        text = D.fix_dashes(str(answer.get("text") or "").strip())
        findings = R.check_tweak("voice", paragraph, text, segs, facts, sources) + R.check_voiced(text, paragraph, facts)
        if not R.blocking(findings):
            return {"text": text, "attempts": attempt, "findings": findings}
        feedback = (f"\n\nYOUR LAST DRAFT:\n{text}\n\nWHAT WAS WRONG, to put right:\n"
                    + "\n".join(f"- {x['message']}" for x in R.blocking(findings)))
    return {"text": None, "attempts": 2, "findings": findings}


def _data(obj):
    """The release as data at the end of a message, for Claude to read and for the fake to parse."""
    import json
    return "\n\nTHE SAME, AS DATA:\n```json\n" + json.dumps(obj, ensure_ascii=False, indent=1) + "\n```"


# ------------------------------------------------------------------ read_details
DETAIL_KEYS = ["artist", "collab_with", "surname", "handle", "x_handle", "artworks", "is_series", "series_name",
               "edition_phrase", "unit", "made_at_mr", "mechanic", "window", "launch_at", "closes_at", "beneficiary",
               "beneficiary_handle", "artist_voice", "quote", "bio", "ordinal"] + [f"title_{i}" for i in range(1, 8)]
DETAILS_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["fields", "unclear"], "properties": {
    "fields": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["key", "value"],
                                          "properties": {"key": {"type": "string", "enum": DETAIL_KEYS}, "value": {"type": "string"}}}},
    "unclear": {"type": "array", "items": {"type": "string"}}}}
_CHOICES = {"is_series": ("yes", "no"), "made_at_mr": ("yes", "no"), "mechanic": ("timed", "draw"),
            "artist_voice": ("first person", "third person")}


def read_details(claude, reply, facts, asked=None):
    """The writer's reply as detail fields, each checked for its form; what doesn't fit is said back.
    `asked` is the one detail the agent had just asked for, which a bare answer is taken to be."""
    import re
    message = (f"THE DETAILS SO FAR:\n" + "\n".join(f"- {k}: {v}" for k, v in D.tidy(facts).items() if v not in ("", None) and k not in D.HOUSE_KEYS)
               + (f"\n\nTHE AGENT HAD JUST ASKED FOR: {asked}\n{D.question(asked, facts)}" if asked else "")
               + f"\n\nWHAT THE WRITER TYPED:\n{reply}")
    answer = claude.ask("read_details", prompt("read_details"), message, DETAILS_SCHEMA, max_tokens=4000)
    fields, unclear = {}, list(answer.get("unclear") or [])
    for f in answer.get("fields") or []:
        k, v = f.get("key"), str(f.get("value") or "").strip()
        if k not in DETAIL_KEYS or not v:
            continue
        if k in _CHOICES and v.lower() not in _CHOICES[k]:
            unclear.append(f"{k}: “{v}”")
            continue
        if k in ("launch_at", "closes_at") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", v):
            unclear.append(f"{k}: “{v}”")
            continue
        if k in ("artworks", "framing_percent"):
            if not v.isdigit() or not (1 <= int(v) <= (7 if k == "artworks" else 100)):
                unclear.append(f"{k}: “{v}”")
                continue
            v = int(v)
        fields[k] = v.lower() if k in _CHOICES else v
    return {"fields": fields, "unclear": unclear}


# ------------------------------------------------------------------ suggest_versions, version_like
VERSIONS_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["versions"], "properties": {
    "versions": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                                            "required": ["angle", "shape", "qualifier", "opener", "hook", "making", "cards"],
                                            "properties": {"angle": {"type": "string"},
                                                           "shape": {"type": "string", "enum": ["classic", "presents", "image"]},
                                                           "qualifier": {"type": "string"}, "opener": {"type": "string"},
                                                           "hook": {"type": "string"}, "making": {"type": "string"},
                                                           "cards": {"type": "array", "items": {"type": "string"}}}}}}}


def _version_findings(v, facts, sources):
    """A version's blocking findings, part by part."""
    blocks = {"qualifier": v["qualifier"], "hook": v["hook"], "making": v["making"],
              **{f"card_{i + 1}": c for i, c in enumerate(v["cards"])}}
    framed = D.opener_framed(facts, blocks)
    out = []
    for key in ("opener", "qualifier", "hook", "making") + tuple(f"card_{i + 1}" for i in range(len(v["cards"]))):
        text = v["opener"] if key == "opener" else blocks.get(key, "")
        if key == "qualifier" and not text:
            continue
        for f in R.blocking(R.check_email_part(key, text, facts, blocks, sources, framed)):
            out.append(f"{'story' if key == 'hook' else 'production line' if key == 'making' else key.replace('_', ' ')}: {f['message']}")
    return out


def _tidy_version(v, facts):
    d = D.derived(facts)
    v = {k: (D.fix_dashes(x.strip()) if isinstance(x, str) else [D.fix_dashes(c.strip()) for c in x]) for k, x in v.items()}
    v["cards"] = (v["cards"] + [""] * d["artworks"])[:d["artworks"]]
    if v["shape"] == "classic":
        v["opener"] = D.opener_framed(facts, {"qualifier": v["qualifier"], "hook": v["hook"]})
    else:
        v["qualifier"] = ""
    return v


def suggest_versions(claude, facts, pages, n=3, angle=None, avoid=(), lessons=()):
    """n versions of the announcement email (or one to a stated angle), from the product pages and the
    details only. Each part of each version is checked; a version that fails goes back once with what
    was wrong, and if it fails again it is not shown. Returns [{angle, shape, qualifier, opener, hook,
    making, cards}], and the findings of any version dropped."""
    f, d = D.tidy(facts), D.derived(facts)
    sources = R.Sources(f, pages, "")
    works = "\n".join(f"{i + 1}. {t}" for i, t in enumerate(d["card_titles"])) or "1. (untitled)"
    ask = (f"Write {n} version{'s' if n > 1 else ''} of the announcement email"
           + (f", taking this angle: {angle}" if angle else ", one of each opener shape where the release allows, each a different angle")
           + ".")
    message = (f"{ask}\n\nTHE DETAILS:\n- artist: {f['artist']} (after the first mention, {d['surname']})\n"
               f"- collaboration with: {f['collab_with'] or f['artist']}; this is our {f['ordinal']} collaboration\n"
               f"- edition phrase, as it is: {f['edition_phrase']}\n- works, in order:\n{works}\n"
               f"- printed at Make-Ready: {f['made_at_mr']}\n"
               + (f"- released in support of {f['beneficiary']}\n" if f["beneficiary"] else "")
               + f"\nTHE PRODUCT PAGES:\n{pages}"
               + ("\n\nNOT THESE, already offered; each new version differs from them in angle and wording:\n"
                  + "\n".join(f"- {x}" for x in avoid) if avoid else "")
               + _notes(lessons)
               + _data({"artist": f["artist"], "surname": d["surname"], "edition_phrase": f["edition_phrase"],
                        "works": d["card_titles"], "beneficiary": f["beneficiary"], "made_at_mr": f["made_at_mr"], "n": n}))
    answer = claude.ask("suggest_versions", prompt("suggest_versions"), message, VERSIONS_SCHEMA, max_tokens=12000)
    good, bad = [], []
    for v in (answer.get("versions") or [])[:n]:
        v = _tidy_version(v, f)
        problems = _version_findings(v, f, sources)
        (bad if problems else good).append((v, problems))
    dropped = []
    if bad:
        again = (message + "\n\nTHESE VERSIONS BROKE RULES; WRITE EACH AGAIN WITH THESE PUT RIGHT:\n"
                 + "\n\n".join(f"VERSION ({v['angle']}):\nopener: {v['opener']}\nstory: {v['hook']}\nproduction: {v['making']}\n"
                               + "\n".join(f"card {i + 1}: {c}" for i, c in enumerate(v['cards']))
                               + "\nWHAT WAS WRONG:\n" + "\n".join(f"- {p}" for p in problems) for v, problems in bad))
        answer = claude.ask("suggest_versions", prompt("suggest_versions"), again, VERSIONS_SCHEMA, max_tokens=12000)
        for v in (answer.get("versions") or [])[:len(bad)]:
            v = _tidy_version(v, f)
            problems = _version_findings(v, f, sources)
            if problems:
                dropped.append(problems)
            else:
                good.append((v, []))
    return {"versions": [v for v, _ in good][:n], "dropped": dropped}


# ------------------------------------------------------------------ explain_changes, propose_lesson
EXPLAIN_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["changes"], "properties": {
    "changes": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                                           "required": ["i", "reason", "question"],
                                           "properties": {"i": {"type": "integer"}, "reason": {"type": "string"},
                                                          "question": {"type": "string"}}}}}}


def explain_changes(claude, changes, context=""):
    """For each change [{part, was, now}], the reason if the change shows it plainly, else one question
    to ask. Returns [{i, reason, question}] with one of the two filled for every change."""
    listed = "\n".join(f"{i}. In the {c['part']}: “{c['was']}” became “{c['now']}”" for i, c in enumerate(changes))
    message = f"{context}\n\nTHE CHANGES:\n{listed}".strip() + _data({"changes": changes})
    answer = claude.ask("explain_changes", prompt("explain_changes"), message, EXPLAIN_SCHEMA, max_tokens=4000)
    by_i = {a.get("i"): a for a in answer.get("changes") or []}
    out = []
    for i, c in enumerate(changes):
        a = by_i.get(i) or {}
        reason, question = (a.get("reason") or "").strip(), (a.get("question") or "").strip()
        if not reason and not question:
            question = f"Why did you change “{c['was']}”?"
        out.append({"i": i, "reason": reason or None, "question": None if reason else question})
    return out


LESSON_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["lesson", "row_kind", "mechanic"], "properties": {
    "lesson": {"type": "string"},
    "row_kind": {"type": "string", "enum": ["", "email", "ig", "twitter", "artist-ig", "artist-twitter", "broadcast"]},
    "mechanic": {"type": "string", "enum": ["", "timed", "draw"]}}}


def propose_lesson(claude, change, reason, artist):
    """One lesson from one change and the writer's reason for it, for the writer to keep, reword or
    drop. A lesson that breaks the house's rules itself, or runs long, goes back once."""
    message = (f"THE ARTIST: {artist}\nTHE CHANGE, in the {change['part']}: “{change['was']}” became “{change['now']}”\n"
               f"THE WRITER'S REASON: {reason}" + _data({"change": change, "reason": reason, "artist": artist}))
    for attempt in (1, 2):
        answer = claude.ask("propose_lesson", prompt("propose_lesson"), message, LESSON_SCHEMA, max_tokens=2000)
        text = D.fix_dashes((answer.get("lesson") or "").strip())
        problems = [f["message"] for f in R.blocking(R.style(text))]
        if not text or len(text.split()) > 40:
            problems.append("A lesson is one sentence of forty words at most.")
        if not problems:
            return {"text": text, "row_kind": answer.get("row_kind") or "", "mechanic": answer.get("mechanic") or ""}
        message += "\n\nYOUR LAST LESSON:\n" + text + "\nWHAT WAS WRONG:\n" + "\n".join(f"- {p}" for p in problems)
    return None


# ------------------------------------------------------------------ route_message
def route_schema(actions):
    return {"type": "object", "additionalProperties": False, "required": ["kind", "action", "detail", "answer"], "properties": {
        "kind": {"type": "string", "enum": ["action", "answer", "refuse"]},
        "action": {"type": "string", "enum": [""] + list(actions)},
        "detail": {"type": "string"}, "answer": {"type": "string"}}}


def route_message(claude, text, step, actions, context=""):
    """What the writer typed, as one of the step's allowed actions, an answer, or a refusal that says
    who can do it. `actions` is {name: what it does}. Nothing here changes the release: the caller
    acts on an action only through the same path as the button for it."""
    allowed = "\n".join(f"- {k}: {v}" for k, v in actions.items())
    message = (f"THE STEP: {step}\n\nALLOWED AT THIS STEP:\n{allowed}\n\n{context}\n\nTHE WRITER TYPED:\n{text}".replace("\n\n\n", "\n\n")
               + _data({"step": step, "actions": list(actions), "text": text}))
    answer = claude.ask("route_message", prompt("route_message"), message, route_schema(actions), max_tokens=3000)
    kind, action = answer.get("kind"), answer.get("action") or ""
    if kind == "action" and action not in actions:
        kind = "refuse"
    reply = (answer.get("answer") or "").strip()
    if kind == "refuse" and not reply:
        reply = "That isn't something the agent may do. You can edit any piece yourself; a template or a rule is changed by a person, for every release."
    words = reply.split()
    if len(words) > 90:
        reply = " ".join(words[:90]) + "…"
    return {"kind": kind, "action": action if action in actions else "", "detail": (answer.get("detail") or "").strip(), "answer": reply}
