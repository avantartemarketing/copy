"""A release's state: where V2 keeps it, and the only place it is read or saved.

The state lives in the campaign page's "Copy generator V2" text property, as JSON. The server keeps
a copy in memory and writes every change through to Notion straight away, one save per action.
gunicorn runs one process (gunicorn.conf.py), so a lock per campaign lets one change at a time into
a release, and the copy in memory can be trusted.

Every save carries a revision number. An action sent from an older revision is refused (Conflict),
so two windows can't silently overwrite each other, as V1's later save does. A revision the cache
doesn't know makes it read Notion again first. A state that fails to load is never replaced: the
error goes back to the writer, and nothing is saved over it.
"""
import copy
import datetime
import json
import threading
from collections import defaultdict

import notion

VERSION = 1                       # the shape of the state; a later shape reads this one


class StoreError(Exception):
    """A state that can't be read or saved; the message is fit to show the writer."""


class Conflict(StoreError):
    def __init__(self, current):
        super().__init__("This release changed in another window. Reload to carry on from there.")
        self.current = current


class TooBig(StoreError):
    pass


def dumps(state):
    return json.dumps(state, ensure_ascii=False, separators=(",", ":"))


def size(state):
    """How many of Notion's 2,000-character pieces the state takes, of the 100 a property holds."""
    return len(notion.chunks_of(dumps(state)))


class Store:
    def __init__(self, backend):
        self.backend = backend
        self.cache = {}
        self._locks = defaultdict(threading.Lock)
        self._guard = threading.Lock()

    def lock(self, campaign_id):
        with self._guard:
            return self._locks[campaign_id]

    def _read(self, campaign_id):
        try:
            text = self.backend.read_state(campaign_id)
        except Exception as e:                       # Notion unreachable, a property missing…
            raise StoreError(f"This release's saved state could not be read, so nothing will be saved over it: {e}")
        if not text:
            return None
        try:
            state = json.loads(text)
        except json.JSONDecodeError:
            raise StoreError("This release's saved state is not readable, so nothing will be saved over it.")
        if not isinstance(state, dict) or "rev" not in state:
            raise StoreError("This release's saved state is not one this version wrote, so nothing will be saved over it.")
        return state

    def get(self, campaign_id, fresh=False):
        """The state, or None for a release V2 has never saved. fresh=True reads Notion again."""
        if fresh or campaign_id not in self.cache:
            state = self._read(campaign_id)
            if state is None:
                return None
            self.cache[campaign_id] = state
        return copy.deepcopy(self.cache[campaign_id])

    def _save(self, campaign_id, state, who):
        state["v"] = VERSION
        state["savedAt"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        state["savedBy"] = who or ""
        n = size(state)
        if n > 100:
            raise TooBig(f"This release's state has grown to {n} pieces of text, and Notion keeps 100 at most.")
        self.backend.write_state(campaign_id, dumps(state))
        self.cache[campaign_id] = copy.deepcopy(state)

    def create(self, campaign_id, state, who=""):
        """Saves a new release's first state at revision 1, unless one is already there, which wins."""
        with self.lock(campaign_id):
            existing = self.get(campaign_id, fresh=True)
            if existing is not None:
                return existing
            state = copy.deepcopy(state)
            state["rev"] = 1
            self._save(campaign_id, state, who)
            return copy.deepcopy(state)

    def change(self, campaign_id, rev, fn, who=""):
        """Applies fn to the state at revision `rev` and saves it as the next revision; returns
        (state, what fn returned). fn changes the state in place; if it raises, nothing is saved."""
        with self.lock(campaign_id):
            state = self.get(campaign_id)
            if state is not None and state["rev"] != rev:
                state = self.get(campaign_id, fresh=True)     # a revision this process doesn't know
            if state is None:
                raise StoreError("This release has no saved state yet.")
            if state["rev"] != rev:
                raise Conflict(state["rev"])
            result = fn(state)
            state["rev"] = rev + 1
            self._save(campaign_id, state, who)
            return copy.deepcopy(state), result
