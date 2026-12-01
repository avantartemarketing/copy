"""Stand-ins for Notion and Claude, so V2 runs end to end with no keys and no risk to the live plan.

`FakeNotion` keeps everything in memory, seeded from tests/fixtures/: three real releases' campaign
pages and plan rows, read from Notion once with reads only. Every write it receives is kept in
`writes`, so a test can say exactly what would have reached Notion, and every call in `calls`, so a
test can count them.
"""
import copy
import json
import pathlib
import threading
import uuid
from collections import defaultdict, deque

from . import claude as C

FIXTURES = pathlib.Path(__file__).resolve().parents[1] / "tests" / "fixtures"


class FakeNotion:
    def __init__(self, fixtures=FIXTURES, fresh=False):
        """fresh=True empties every row's copy, as a plan looks before anyone has written into it."""
        self.lock = threading.Lock()
        self.campaigns, self.rows, self.states = {}, {}, {}
        self.v1_drafts, self.lessons = {}, {}
        self.writes, self.calls = [], []
        for d in sorted(pathlib.Path(fixtures).iterdir()) if pathlib.Path(fixtures).exists() else []:
            if not (d / "campaign.json").exists():
                continue
            camp = json.loads((d / "campaign.json").read_text(encoding="utf-8"))
            camp["slug"] = d.name
            self.campaigns[camp["id"]] = camp
            rows = json.loads((d / "rows.json").read_text(encoding="utf-8")) if (d / "rows.json").exists() else []
            if fresh:
                for r in rows:
                    r["copy"], r["has_copy"] = "", False
            self.rows[camp["id"]] = rows

    def _log(self, name, *args):
        self.calls.append((name,) + args)

    # ---- campaigns and their plan rows
    def list_campaigns(self):
        self._log("list_campaigns")
        return [copy.deepcopy(c) for c in self.campaigns.values()]

    def campaign(self, campaign_id):
        self._log("campaign", campaign_id)
        c = self.campaigns.get(campaign_id)
        return copy.deepcopy(c) if c else None

    def plan_rows(self, campaign_id):
        self._log("plan_rows", campaign_id)
        return copy.deepcopy(self.rows.get(campaign_id, []))

    def write_rows(self, rows):
        """rows: [{id, text}], as notion.write_rows takes them, and the same answer back."""
        self._log("write_rows", len(rows))
        written, failed = [], []
        with self.lock:
            index = {r["id"]: r for rs in self.rows.values() for r in rs}
            for r in rows:
                row = index.get(r["id"])
                if row is None:
                    failed.append({"id": r["id"], "error": "No such row."})
                    continue
                text = (r.get("text") or "").strip()
                row["copy"], row["has_copy"] = text, bool(text)
                self.writes.append((r["id"], text))
                written.append(r["id"])
        return {"written": written, "failed": failed}

    # ---- V2's own state, and V1's draft (read only, for the rows V1 wrote)
    def read_state(self, campaign_id):
        self._log("read_state", campaign_id)
        return self.states.get(campaign_id)

    def write_state(self, campaign_id, text):
        self._log("write_state", campaign_id, len(text))
        self.states[campaign_id] = text

    def read_v1_draft(self, campaign_id):
        self._log("read_v1_draft", campaign_id)
        return copy.deepcopy(self.v1_drafts.get(campaign_id))

    # ---- the shared lessons
    def list_lessons(self):
        self._log("list_lessons")
        return [copy.deepcopy(x) for x in self.lessons.values()]

    def save_lesson(self, lesson):
        """Creates the lesson if it has no id, else replaces it; returns it with its id."""
        self._log("save_lesson", lesson.get("id"))
        lesson = copy.deepcopy(lesson)
        lesson.setdefault("id", str(uuid.uuid4()))
        self.lessons[lesson["id"]] = lesson
        return copy.deepcopy(lesson)


class FakeClaude:
    """Claude as the skills see it, scripted. Answers are queued per skill and handed out in order;
    an answer is a dict, a function of the message (for answers that depend on it), or an error from
    claude.py to raise. `defaults` answer a skill whose queue is empty. Every call is kept in `calls`,
    and every schema is checked as the real client checks it."""

    model, effort = "fake", "fake"

    def __init__(self, defaults=None):
        self.queue, self.calls, self.defaults = defaultdict(deque), [], dict(defaults or {})

    def script(self, skill, *answers):
        self.queue[skill].extend(answers)
        return self

    def ask(self, skill, system, user, schema, max_tokens=4000):
        problems = C.schema_problems(schema)
        if problems:
            raise ValueError(f"{skill}: schema not fit for structured outputs: {problems}")
        self.calls.append({"skill": skill, "system": system, "user": user, "schema": schema})
        if self.queue[skill]:
            answer = self.queue[skill].popleft()
        elif skill in self.defaults:
            answer = self.defaults[skill]
        else:
            raise C.Unavailable(f"The fake Claude has no answer for {skill}.")
        if isinstance(answer, Exception):
            raise answer
        if isinstance(answer, type) and issubclass(answer, Exception):
            raise answer(f"{skill}: scripted {answer.__name__}")
        if callable(answer):
            answer = answer(user)
        return copy.deepcopy(answer)


def _data(user):
    """The data block every skill's message ends with."""
    import re
    m = re.search(r"```json\n(.*?)\n```", user, re.S)
    return json.loads(m.group(1)) if m else {}


def _versions(user):
    d = _data(user)
    artist, ed, works, n = d.get("artist", "the artist"), d.get("edition_phrase") or "a new limited edition print", d.get("works") or [], d.get("n", 3)
    ben = f", released in support of {d['beneficiary']}" if d.get("beneficiary") else ""
    making = ("To create the edition, printmakers at Make-Ready translated the design into a silkscreen, layer by layer."
              if d.get("made_at_mr", "yes") != "no" else "The edition was printed by hand, layer by layer, from the original design.")
    lines = ["turns a familiar story towards the present, drawn with care and printed in bold, even colour",
             "sets a quiet figure against a crowded ground, with every line kept as the artist drew it",
             "holds two moods at once, playful at first sight and unsettling the longer it is looked at"]
    named = f"‘{works[0]}’" if len(works) == 1 else "the edition"

    def cards(k):
        return [f"A work that {lines[(k + i) % 3]}." for i in range(len(works) or 1)]
    base = [
        {"angle": "What happens in the work", "shape": "classic", "qualifier": "", "opener": "",
         "hook": f"{named[:1].upper() + named[1:]} turns a familiar story towards the present. Its figures are drawn with care, and the colour is bold and even.",
         "making": making, "cards": cards(0)},
        {"angle": "How it was made", "shape": "presents", "qualifier": "",
         "opener": f"In our latest collaboration, {artist} presents {ed}, drawn by hand and printed layer by layer{ben}.",
         "hook": f"Every line in {named} was drawn by hand before it was printed. The colour sits flat and bright across the sheet.",
         "making": making, "cards": cards(1)},
        {"angle": "Why it matters now", "shape": "image", "qualifier": "",
         "opener": f"Familiar stories turn strange in {ed} by {artist}{ben}.",
         "hook": f"{named[:1].upper() + named[1:]} takes an old story and asks what it means now. The answer is playful at first, and unsettling after.",
         "making": making, "cards": cards(2)},
    ]
    return {"versions": (base * 3)[:n]}


def _read_details(user):
    """The fake reads nothing but a bare answer to the one thing asked for."""
    import re
    asked = re.search(r"^THE AGENT HAD JUST ASKED FOR: (\S+)$", user, re.M)
    reply = user.split("WHAT THE WRITER TYPED:\n", 1)[-1].strip()
    if not asked or not reply:
        return {"fields": [], "unclear": [reply] if reply else []}
    return {"fields": [{"key": asked[1], "value": reply.lstrip("@")}], "unclear": []}


def _rewrite(user):
    import re
    must = dict(re.findall(r"^- (The work|The edition|The artist|How to act|The time): (.*)$", user, re.M))
    ben_line = re.search(r"^- In support of (.*)$", user, re.M)
    if ben_line:
        must["In support of"] = ben_line[1]
    lead = re.search(r"It begins “([^”]+)”", user)
    act = must.get("How to act", "")
    link = act.rsplit(" ", 1)[-1] if act else "https://avantarte.com"
    day = re.search(r"(?:launches on|closing on) (\d{1,2} [A-Z][a-z]+)(?: at (\d\d:\d\d UK time))?", act)
    at = (day and day[2]) or (re.match(r"\d\d:\d\d UK time", must.get("The time", "")) or [""])[0]
    when = f"{day[1]} at {at}" if day and at else ""         # asked for, or offered only if it fits: the fake always gives it
    artist = must.get("The artist", "the artist").rstrip(".")
    who = "with Avant Arte" if artist == "in the first person" else f"by {artist}"
    ben = f" in support of {must['In support of'].rstrip('.')}" if "In support of" in must else ""
    first = f"{lead[1] if lead else 'Announcing'} {must.get('The work', 'the work').rstrip('.')}, {must.get('The edition', 'a new limited edition print').rstrip('.')} {who}{ben}, which turns a familiar story towards the present."
    second = f"{'Closes' if 'draw' in act else 'Launches'} {when}: {link}"
    return {"tweet": first + "\n\n" + second}


def _voice(user):
    import re
    d = user.split("THE PARAGRAPH AS IT STANDS:\n", 1)[-1].split("\n\nNOTES", 1)[0].split("\n\nTHE SAME", 1)[0]
    name = re.search(r"THE ARTIST: (.*?) \(after the first mention, (.*?)\)", user)
    text = d
    if name:
        for n in (name[1], name[2]):
            text = re.sub(rf"\b{re.escape(n)}'s\b", "my", text)
            text = re.sub(rf"\b{re.escape(n)}\b (\w+?)s\b", r"I \1", text)
            text = re.sub(rf"\b{re.escape(n)}\b", "I", text)
    text = re.sub(r"\b(his|her|their)\b", "my", text)
    text = re.sub(r"\b(His|Her|Their)\b", "My", text)
    return {"text": text}


def _route(user):
    d = _data(user)
    text, actions = d.get("text", ""), d.get("actions", [])
    hit = next((a for a in actions if a.replace("_", " ") in text.lower()), "")
    if hit:
        return {"kind": "action", "action": hit, "detail": "", "answer": ""}
    if text.strip().endswith("?"):
        return {"kind": "answer", "action": "", "detail": "", "answer": "Each piece says which rule shaped it, under the copy."}
    return {"kind": "refuse", "action": "", "detail": "", "answer": ""}


def default_claude():
    """A fake Claude with an answer for every skill, each within the rules, for running V2 locally
    and end to end with no key. Its copy is deliberately plain: it tests the flow, not the writing."""
    return FakeClaude(defaults={
        "suggest_versions": _versions,
        "rewrite_tweet": _rewrite,
        "voice": _voice,
        "read_details": _read_details,
        "explain_changes": lambda user: {"changes": [{"i": i, "reason": "", "question": f"Why did you change “{c['was']}”?"}
                                                     for i, c in enumerate(_data(user).get("changes", []))]},
        "propose_lesson": lambda user: {"lesson": f"{_data(user).get('reason', 'Keep it plain').rstrip('.')}, for {_data(user).get('artist', 'this artist')}.",
                                        "row_kind": "", "mechanic": ""},
        "route_message": _route,
    })
