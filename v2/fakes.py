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
