"""Copy Generator V2: one conversation with an agent, mounted beside V1 at /v2.

The agent proposes and the code decides. `rules.py`, `plan.py`, `details.py` and `provenance.py` are
plain code; `agent.py` and `claude.py` are the only places Claude is called; `store.py` is the only
place a release's state is read or saved. V1's modules (render, bridge, validate) are used as they
are and never edited for V2. The plan this follows is intent/copy-generator-v2.plan.md.
"""
import os

from flask import Blueprint

bp = Blueprint("v2", __name__)

# Until Tom picks from the tweet eval (the plan's decision 4), V2 runs on the default model.
DEFAULT_MODEL = "claude-opus-5-5"
DEFAULT_EFFORT = "medium"


def settings():
    """What V2 is running on, as the health check reports it. No secrets: only names and switches."""
    return {
        "model": os.environ.get("CLAUDE_MODEL_V2") or DEFAULT_MODEL,
        "effort": os.environ.get("CLAUDE_EFFORT_V2") or DEFAULT_EFFORT,
        "state_property": os.environ.get("NOTION_PROP_STATE_V2") or "Copy generator V2",
        "lessons": bool(os.environ.get("NOTION_LESSONS_DATABASE_ID")),
        "mode": mode(),
    }


def mode():
    """live: Notion read and written. dry-run: Notion read, every write kept in memory instead.
    fake: no Notion at all, the fixtures in tests/ stand in for it."""
    if os.environ.get("V2_FAKES") == "1":
        return "fake"
    if os.environ.get("V2_DRY_RUN") == "1":
        return "dry-run"
    return "live"


from . import routes  # noqa: E402,F401  registers the routes on bp
