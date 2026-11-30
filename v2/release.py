"""A release in V2: its state, and what each of the writer's actions does to it.

The state is a plain dict, saved whole by store.py on every action. It keeps what the writer gave,
chose, edited and approved, Claude's answers (so nothing is asked twice), and the log of every edit
and approval. What can be worked out again is worked out when needed: the templates' text, the
agent's proposal, and whose words are where.

The pieces' rules, from the plan and the Rules board:
- Approving needs the exact text the writer saw (its hash), and runs the rules again. Claude's text
  never reaches the writer breaking a rule; the writer's own edit may, and approving it then takes a
  second press that names the rule broken. A tweet over X's limit can't be approved at all.
- A change to the details or the email renders the plan again. A piece whose text is unchanged keeps
  its approval; one whose text changed needs approving again, and what was approved is kept to
  compare. A writer's edit is kept where the proposal under it is unchanged, and otherwise shown
  beside the new proposal for the writer to choose.
- Write writes approved text only, keeps copy someone else wrote unless the writer chose Replace, and
  counts a row that already holds its approved text as written.
"""
import datetime

from validate import x_len

from . import details as D
from . import lessons as L
from . import plan as PL
from . import rules as R

STAGES = ("details", "descriptions", "versions", "email", "debrief", "plan", "done")
EMAIL_PARTS = ("opener", "qualifier", "hook", "making")


class ActionError(Exception):
    """An action the rules don't allow; the message is fit to show the writer."""


class NeedsConfirmation(ActionError):
    def __init__(self, findings):
        super().__init__("Your edit breaks " + ("a rule" if len(findings) == 1 else f"{len(findings)} rules")
                         + ": approve it again to say you mean it.")
        self.findings = findings


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log(state, who, what, **kw):
    state["log"].append({"at": now(), "by": who, "what": what, **kw})


def diff(before, after, context=4):
    """What an edit changed, compactly: each changed stretch with the words just before it, as
    [{"near", "was", "now"}]. The log keeps this rather than whole pieces, which run long."""
    import re
    from difflib import SequenceMatcher
    a, b = re.findall(r"\S+|\n", before or ""), re.findall(r"\S+|\n", after or "")
    out = []
    for op, i1, i2, j1, j2 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op != "equal":
            out.append({"near": " ".join(a[max(0, i1 - context):i1]).replace("\n", "¶"),
                        "was": " ".join(a[i1:i2]).replace(" \n ", "\n"), "now": " ".join(b[j1:j2]).replace(" \n ", "\n")})
    return out


def new_state(campaign):
    """A release as V2 starts it: the details its campaign in Notion gives, and nothing else yet."""
    return {
        "campaign": {k: campaign.get(k) for k in ("id", "name", "dates")},
        "stage": "details", "facts": D.from_campaign(campaign), "lead": 0,
        "page": {"description": "", "medium": "", "more": []},
        "versions": [], "chosen": None, "email": {}, "email_from": {}, "email_done": None, "debrief": [],
        "show_all": False, "shapes": {}, "keep": {}, "wrote": {}, "memo": {"rewrites": {}},
        "pieces": [], "log": [], "thread": [], "written_at": None,
    }


# ------------------------------------------------------------------ the release as V1's engine reads it
def blocks(state):
    """The writer's email as V1's blocks: opener, qualifier, story (hook), production (making), cards."""
    e = state.get("email") or {}
    out = {k: (e.get(k) or "").strip() for k in EMAIL_PARTS}
    for i in range(1, D.derived(state["facts"])["artworks"] + 1):
        out[f"card_{i}"] = (e.get(f"card_{i}") or "").strip()
    return out


def v1(state, rows=None):
    """The state V1's page would send for this release, for bridge.brief_from_state."""
    b = blocks(state)
    dates = PL.plan_dates(rows, state["facts"], state.get("shapes"), state.get("show_all")) if rows else {}
    return {"facts": state["facts"], "blocks": b, "page": state["page"], "lead": state.get("lead", 0), "dates": dates,
            "opener": b["opener"] or D.opener_framed(state["facts"], b, state.get("lead", 0))}


def pages_text(state):
    pg = state.get("page") or {}
    parts = [pg.get("description", ""), pg.get("medium", "")]
    for m in pg.get("more") or []:
        parts += [m.get("description", ""), m.get("medium", "")]
    return "\n\n".join(p for p in parts if p)


def email_text(state):
    return "\n\n".join(v for v in blocks(state).values() if v)


def sources(state):
    from bridge import brief_from_state
    return R.Sources(state["facts"], pages_text(state), email_text(state), brief_from_state(v1(state)))


def where(state):
    """What a lesson is matched on, for this release."""
    f = D.tidy(state["facts"])
    return {"artist": f["artist"], "release": (state.get("campaign") or {}).get("id", ""), "mechanic": f["mechanic"]}


def kind_of(key):
    fam = PL.BY_KEY[key]["family"] if key in PL.BY_KEY else ""
    return {"twitter": "tweet", "artist-twitter": "tweet", "email": "email", "ig": "caption", "artist-ig": "caption"}.get(fam, "")


# ------------------------------------------------------------------ the plan
def piece(state, piece_id):
    p = next((p for p in state["pieces"] if p["id"] == piece_id), None)
    if p is None:
        raise ActionError("There is no such piece in this release's plan.")
    return p


def current(entry, derived):
    """The text a piece stands at: the writer's edit, where the proposal under it is unchanged, else
    the agent's proposal."""
    return entry["edit"] if entry.get("edit") and not entry.get("stale_edit") else derived["proposed"]


def build(state, rows, claude, lessons=(), parallel=True):
    """Places the plan's rows, asks the agent for its proposal (reusing Claude's earlier answers where
    their source is unchanged), and brings the state's pieces up to date. Returns the derived pieces:
    {id, n, key, rows, template, proposed, changes, waiting}, and every row's placement."""
    st1 = v1(state, rows)
    w = where(state)
    placements = PL.place(rows, st1, state.get("shapes"), state.get("show_all"), L.placements(lessons, **w))
    proposed = PL.propose(PL.pieces(placements), st1, claude, sources(state), lessons=L.notes(lessons, **w),
                          parallel=parallel, memo=state.setdefault("memo", {"rewrites": {}}))
    _merge(state, proposed)
    return proposed, placements


def _merge(state, proposed):
    old = {p["id"]: p for p in state["pieces"]}
    out = []
    for d in proposed:
        e = old.get(d["id"]) or {"id": d["id"], "status": "new", "edit": None, "edit_for": None, "stale_edit": False,
                                 "approved": None, "previous": None, "thread": []}
        e.update(n=d["n"], key=d["key"], rows=[r["id"] for r in d["rows"]], waiting=d.get("waiting"))
        e["stale_edit"] = bool(e.get("edit")) and e.get("edit_for") != PL.hash_text(d["proposed"])
        text = current(e, d)
        if e.get("approved") and e["approved"]["hash"] != PL.hash_text(text):
            e["previous"], e["approved"], e["status"] = e["approved"], None, "changed"
            log(state, "agent", "approval reset", piece=d["id"], why="Its text changed with the details or the email.")
        elif e.get("approved"):
            e["status"] = "approved"
        elif e["stale_edit"]:
            e["status"] = "changed"
        elif d.get("waiting"):
            e["status"] = "waiting"
        elif e["status"] not in ("changed",):
            e["status"] = "edited" if e.get("edit") else "new"
        out.append(e)
    for gone in old.keys() - {d["id"] for d in proposed}:
        log(state, "agent", "piece gone", piece=gone, why="The plan's rows no longer place it.")
    state["pieces"] = out
    # the writer's own email was approved when they finished it
    if state.get("email_done"):
        for e, d in zip(out, proposed):
            if d["key"] == "email:announce" and e["status"] == "new":
                e["approved"] = {"text": d["proposed"], "hash": PL.hash_text(d["proposed"]), "by": state["email_done"]["by"],
                                 "at": state["email_done"]["at"], "confirmed": [], "with_email": True}
                e["status"] = "approved"


def _derived(proposed, piece_id):
    d = next((d for d in proposed if d["id"] == piece_id), None)
    if d is None:
        raise ActionError("There is no such piece in this release's plan.")
    return d


def approve(state, proposed, piece_id, text_hash, who, confirm=()):
    """Approves the piece at exactly the text the writer saw."""
    e, d = piece(state, piece_id), _derived(proposed, piece_id)
    if e.get("stale_edit"):
        raise ActionError("The copy under your edit changed. Choose your edit or the new text first.")
    text = current(e, d)
    if PL.hash_text(text) != text_hash:
        raise ActionError("This piece changed since you saw it. Look at it again before you approve it.")
    kind = kind_of(d["key"])
    if kind == "tweet" and x_len(text) > R.X_LIMIT:
        raise ActionError(f"This tweet is {x_len(text)} characters as X counts them, over X's limit of {R.X_LIMIT}. "
                          "Make it shorter before you approve it.")
    broken = R.introduced(d["proposed"], text, kind, sources(state)) if e.get("edit") else []
    if broken and not {f["rule"] for f in broken} <= set(confirm or ()):
        raise NeedsConfirmation(broken)
    e["approved"] = {"text": text, "hash": text_hash, "by": who, "at": now(), "confirmed": sorted({f["rule"] for f in broken})}
    e["status"], e["previous"] = "approved", None
    rw = state["memo"]["rewrites"].get(piece_id)
    if rw and rw.get("text") == text:
        rw["approved"] = True
    log(state, who, "approved", piece=piece_id, **({"confirmed": e["approved"]["confirmed"]} if broken else {}))
    return e


def edit(state, proposed, piece_id, text, who):
    """The writer's own text for a piece. Its approval, if any, goes, and the agent may ask why."""
    e, d = piece(state, piece_id), _derived(proposed, piece_id)
    text = "\n".join(line.rstrip() for line in (text or "").strip("\n").split("\n"))
    before = current(e, d)
    if PL.norm_text(text) == PL.norm_text(before):
        return e
    if e.get("approved"):
        e["previous"], e["approved"] = e["approved"], None
    e.update(edit=text, edit_for=PL.hash_text(d["proposed"]), stale_edit=False, status="edited", asked=False)
    if PL.norm_text(text) == PL.norm_text(d["proposed"]):
        e.update(edit=None, edit_for=None, status="new")
    log(state, who, "edit", piece=piece_id, diff=diff(before, text))
    return e


def choose(state, proposed, piece_id, which, who):
    """Where the copy under a writer's edit changed: keep the edit ("mine") or take the new text ("new")."""
    e, d = piece(state, piece_id), _derived(proposed, piece_id)
    if not e.get("stale_edit"):
        raise ActionError("There is nothing to choose between on this piece.")
    if which == "mine":
        e.update(edit_for=PL.hash_text(d["proposed"]), stale_edit=False, status="edited")
    elif which == "new":
        e.update(edit=None, edit_for=None, stale_edit=False, status="new")
    else:
        raise ActionError("Choose your edit or the new text.")
    log(state, who, "chose", piece=piece_id, which=which)
    return e


def put_back(state, proposed, piece_id, to, who):
    """Puts a piece back to the text the writer approved ("approved"), the agent's proposal
    ("proposal") or the templates' own text ("template")."""
    e, d = piece(state, piece_id), _derived(proposed, piece_id)
    if to == "approved":
        was = (e.get("approved") or e.get("previous") or {}).get("text")
        if not was:
            raise ActionError("This piece has never been approved.")
        edit(state, proposed, piece_id, was, who)
        e = piece(state, piece_id)
        over = kind_of(d["key"]) == "tweet" and x_len(was) > R.X_LIMIT
        if PL.hash_text(current(e, d)) == PL.hash_text(was) and not over:
            e["approved"] = dict(e.get("previous") or {}, text=was, hash=PL.hash_text(was), by=who, at=now())
            e["status"], e["previous"] = "approved", None
    elif to == "proposal":
        edit(state, proposed, piece_id, d["proposed"], who)
    elif to == "template":
        edit(state, proposed, piece_id, d["template"], who)
    else:
        raise ActionError("Put back to what?")
    log(state, who, "put back", piece=piece_id, to=to)
    return piece(state, piece_id)


# ------------------------------------------------------------------ writing into Notion
def to_write(state, rows):
    """What Write would do, row by row: write the approved text; skip a row that holds it already; keep
    copy someone else wrote unless the writer chose Replace; never write a piece not approved."""
    by_id = {r["id"]: r for r in rows}
    out = {"write": [], "same": [], "kept": [], "unapproved": [], "missing": []}
    for e in state["pieces"]:
        for rid in e["rows"]:
            row = by_id.get(rid)
            if row is None:
                out["missing"].append(rid)
            elif not e.get("approved"):
                out["unapproved"].append(rid)
            elif PL.row_same(row, e["approved"]["text"]):
                out["same"].append(rid)
            elif PL.keep_of(row, state.get("keep"), state.get("wrote")):
                out["kept"].append(rid)
            else:
                out["write"].append({"id": rid, "text": e["approved"]["text"]})
    return out


def write(state, rows, backend, who):
    """Writes the approved pieces into their rows, from rows read again just now. Each row is marked as
    the tool's own as soon as Notion confirms it, and a row already holding its text is marked too, so a
    lost reply can't later make the tool's copy look like someone else's."""
    plan = to_write(state, rows)
    by_id = {r["id"]: r for r in rows}
    result = backend.write_rows(plan["write"]) if plan["write"] else {"written": [], "failed": []}
    text_of = {w["id"]: w["text"] for w in plan["write"]}
    for rid in result.get("written", []):
        state["wrote"][rid] = PL.hash_text(text_of[rid])
    for rid in plan["same"]:
        state["wrote"][rid] = PL.hash_text(by_id[rid]["copy"])
    state["written_at"] = now()
    log(state, who, "write", written=len(result.get("written", [])), same=len(plan["same"]), kept=len(plan["kept"]),
        failed=len(result.get("failed", [])))
    return dict(plan, written=result.get("written", []), failed=result.get("failed", []))
