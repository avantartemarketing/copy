"""The agent: a fixed set of narrow skills, each one call to Claude through claude.py.

A skill builds the message from the release, asks for JSON in a schema, and checks the answer with
rules.py before anyone sees it. An answer that fails goes back once with what was wrong; if it fails
again the skill says so and returns nothing to show. No skill can approve, write to Notion or reword
a house line: none is given a way to.
"""
import pathlib

from validate import x_len

from . import details as D
from . import rules as R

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
    act = (f"it is a draw closing on {d['close_date']} at {d['close_time']}" if d["draw"]
           else f"it launches on {d['launch_date']} at {d['launch_time']} for {f['window']}")
    must = []
    if lead:
        must.append(f"It begins “{lead}”, exactly as the tweet as written begins.")
    must.append(f"The work: {d['work']}.")
    must.append(f"The edition: {f['edition_phrase'] or 'a new limited edition ' + f['unit']}.")
    must.append("The artist: in the first person." if artist_tweet and first else f"The artist: {artist_x}.")
    if f["beneficiary"]:
        must.append(f"In support of {f['beneficiary']}.")
    must.append(f"How to act: {act}, ending with this link exactly as given: {f['link']}")
    spare_low, spare_high = max(0, low - floor), max(0, high - floor)
    text = (f"THE TWEET AS IT STANDS ({x_len(orig)} characters as X counts them; X's limit is {R.X_LIMIT}):\n{orig}\n\n"
            f"WHO IS SPEAKING: {who}\n\n"
            "IT MUST SAY:\n" + "\n".join(f"- {m}" for m in must) + "\n\n"
            f"LENGTH: aim for {low} to {high} characters as X counts them, and never more than {ceiling}. "
            f"The fixed parts above come to about {floor}, which leaves {spare_low} to {spare_high} characters "
            f"for the idea from the story: about {max(3, spare_low // 6)} to {max(4, spare_high // 6)} words.\n\n"
            f"THE STORY THE IDEA COMES FROM:\n{(blocks or {}).get('hook', '').strip()}")
    if last:
        text += f"\n\nTHE VERSION APPROVED LAST TIME, before the copy changed; keep its wording wherever it still holds:\n{last}"
    return text + _notes(lessons), (low, high, ceiling), floor


def rewrite_tweet(claude, orig, facts, blocks, sources, artist_tweet=False, last=None, lessons=()):
    """A tweet over X's limit, written again whole and short.

    Claude is given the target as a number of characters and the server counts, because a model
    can't count characters. A draft over the top of its band, or one that breaks a rule, goes back
    once with its count and what was wrong. The second draft stands if it breaks no rule (the band
    is an aim, the ceiling a rule); if it does, there is nothing to show, and the piece waits for the
    writer. Errors from Claude itself (refusal, cut off, unreachable) are raised as claude.ClaudeError."""
    message, (low, high, ceiling), floor = tweet_brief(orig, facts, blocks, artist_tweet, last, lessons)
    drafts, feedback, findings = [], "", []
    for attempt in (1, 2):
        answer = claude.ask("rewrite_tweet", prompt("rewrite_tweet"), message + feedback, TWEET_SCHEMA, max_tokens=4000)
        tweet = D.fix_dashes(str(answer.get("tweet") or "").strip())
        n = x_len(tweet)
        findings = R.check_rewrite(tweet, facts, blocks, orig, sources, artist_tweet)
        drafts.append({"tweet": tweet, "length": n, "findings": findings})
        if not R.blocking(findings) and (n <= high or attempt == 2):
            return {"tweet": tweet, "length": n, "target": [low, high, ceiling], "floor": floor,
                    "attempts": attempt, "findings": findings, "drafts": drafts}
        wrong = [f["message"] for f in R.blocking(findings)]
        if n > high:
            wrong.insert(0, f"It runs to {n} characters as X counts them; the target is {low} to {high}. "
                            f"Cut the idea down to about {max(3, (high - floor) // 6)} words.")
        feedback = (f"\n\nYOUR LAST DRAFT ({n} characters as X counts them):\n{tweet}\n\n"
                    "WHAT WAS WRONG, to put right:\n" + "\n".join(f"- {w}" for w in wrong))
    return {"tweet": None, "length": drafts[-1]["length"], "target": [low, high, ceiling], "floor": floor,
            "attempts": 2, "findings": findings, "drafts": drafts}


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
