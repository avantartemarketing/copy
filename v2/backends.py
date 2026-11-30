"""Notion as V2 reaches it: the real one, a dry run, or the fake (v2/fakes.py), all with one face.

live:    reads and writes Notion through notion.py.
dry-run: reads the real Notion and keeps every write in memory, V2's own saves included, so a real
         campaign can be run end to end without touching the live plan.
fake:    no Notion at all; the releases in tests/fixtures stand in for it.
"""
import copy
import json
import os
import threading
import uuid

import notion

from . import lessons as L
from . import mode


def state_property():
    return os.environ.get("NOTION_PROP_STATE_V2") or "Copy generator V2"


class RealNotion:
    def list_campaigns(self):
        return notion.campaigns()

    def campaign(self, campaign_id):
        hit = next((c for c in notion.campaigns() if c["id"] == campaign_id), None)
        if hit:
            return hit
        page = notion._call("GET", f"/pages/{campaign_id}")
        rows = notion._campaign_rows({"results": [page]})
        return rows[0] if rows else None

    def plan_rows(self, campaign_id):
        return notion.rows_for_campaign(campaign_id=campaign_id)

    def write_rows(self, rows):
        return notion.write_rows(rows)

    def read_state(self, campaign_id):
        return notion.read_text(campaign_id, state_property()) or None

    def write_state(self, campaign_id, text):
        notion.write_text(campaign_id, state_property(), text)

    def read_v1_draft(self, campaign_id):
        try:
            return notion.draft(campaign_id)
        except notion.NotionError:
            return None

    def list_lessons(self):
        db = os.environ.get("NOTION_LESSONS_DATABASE_ID")
        if not db:
            return []
        out, cursor = [], None
        while True:
            body = {"page_size": 100, **({"start_cursor": cursor} if cursor else {})}
            res = notion._call("POST", f"/databases/{db}/query", json=body)
            out += [L.from_page(p) for p in res.get("results", [])]
            if not res.get("has_more"):
                return out
            cursor = res.get("next_cursor")

    def save_lesson(self, lesson):
        db = os.environ.get("NOTION_LESSONS_DATABASE_ID")
        if not db:
            raise notion.NotionError("Lessons need a database: set NOTION_LESSONS_DATABASE_ID.")
        props = L.to_properties(lesson)
        if lesson.get("id"):
            page = notion._call("PATCH", f"/pages/{lesson['id']}", json={"properties": props})
        else:
            page = notion._call("POST", "/pages", json={"parent": {"database_id": db}, "properties": props})
        return L.from_page(page)


class DryRunNotion(RealNotion):
    """The real Notion for reads; every write kept here instead, and read back from here."""

    def __init__(self):
        self.lock = threading.Lock()
        self.states, self.copy, self.lessons, self.writes = {}, {}, {}, []

    def plan_rows(self, campaign_id):
        rows = super().plan_rows(campaign_id)
        for r in rows:
            if r["id"] in self.copy:
                r["copy"], r["has_copy"] = self.copy[r["id"]], bool(self.copy[r["id"]])
        return rows

    def write_rows(self, rows):
        with self.lock:
            for r in rows:
                self.copy[r["id"]] = (r.get("text") or "").strip()
                self.writes.append((r["id"], self.copy[r["id"]]))
        return {"written": [r["id"] for r in rows], "failed": []}

    def read_state(self, campaign_id):
        if campaign_id in self.states:
            return self.states[campaign_id]
        try:
            return super().read_state(campaign_id)
        except notion.NotionError as e:
            if "needs a text property" in str(e):
                return None                            # nothing is ever written to Notion in a dry run
            raise

    def write_state(self, campaign_id, text):
        self.states[campaign_id] = text

    def list_lessons(self):
        mine = dict(self.lessons)
        return [x for x in super().list_lessons() if x["id"] not in mine] + [copy.deepcopy(x) for x in mine.values()]

    def save_lesson(self, lesson):
        lesson = copy.deepcopy(lesson)
        lesson.setdefault("id", "dry-" + uuid.uuid4().hex[:12])
        self.lessons[lesson["id"]] = lesson
        return copy.deepcopy(lesson)


_BACKEND = {"which": None, "it": None}


def backend():
    """The backend for the mode V2 runs in, made once."""
    m = mode()
    if _BACKEND["which"] != m:
        if m == "fake":
            from .fakes import FakeNotion
            _BACKEND["it"] = FakeNotion(fresh=True)
        else:
            _BACKEND["it"] = DryRunNotion() if m == "dry-run" else RealNotion()
        _BACKEND["which"] = m
    return _BACKEND["it"]
