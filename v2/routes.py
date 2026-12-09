"""V2's pages and API. The pages are one HTML file and its modules, served from tool/v2/; the API
lives under /api/v2/. V1's gate in app.py covers every path here, so nothing is reached signed out.

Every action on a release goes to one endpoint with the revision the browser holds, and comes back
with the release as the browser shows it (the view). The long ones (versions, the plan) stream
their progress first, over the same POST, as the BI dashboard's agent does. Nothing Claude says is
acted on by itself: what the writer types comes back as an answer, a refusal, or a button for an
allowed action, which the writer presses like any other.
"""
import copy
import json
import os
import pathlib
import queue
import threading
import time

from flask import Response, abort, jsonify, request, send_from_directory

import notion

from . import agent as A
from . import bp, mode, settings
from . import details as D
from . import lessons as L
from . import plan as PL
from . import provenance as P
from . import release as RL
from . import rules as R
from .claude import Claude, ClaudeError, Unavailable
from .store import Conflict, Store, StoreError

TOOL = pathlib.Path(__file__).resolve().parents[1] / "tool" / "v2"


# ------------------------------------------------------------------ pages
@bp.get("/")
@bp.get("/c/<cid>")
@bp.get("/c/<cid>/<slug>")
@bp.get("/learned")
@bp.get("/rules")
def page(cid="", slug=""):
    """Every address is the same page; app.js reads the path and shows the right screen. The addresses
    it had under /v2 are sent on from app.py."""
    return send_from_directory(TOOL, "index.html", max_age=0)


@bp.get("/v2/assets/<path:path>")
def assets(path):
    """The page's modules, styles and vendored libraries. Nothing outside tool/v2/ is served."""
    if path.startswith(("..", "/")) or "\\" in path:
        abort(404)
    return send_from_directory(TOOL, path, max_age=0)


# ------------------------------------------------------------------ the service: Notion, the store, Claude
class Service:
    def __init__(self):
        from .backends import backend
        self.backend = backend()
        self.store = Store(self.backend)
        self.rows, self.lessons = {}, {"at": 0.0, "list": []}
        if mode() == "fake" or os.environ.get("V2_FAKE_CLAUDE") == "1":
            from .fakes import default_claude          # the fake's answers: for runs with no key
            self.claude = default_claude()
        else:
            self.claude = Claude()

    def plan_rows(self, cid, fresh=False):
        if fresh or cid not in self.rows:
            self.rows[cid] = self.backend.plan_rows(cid)
        return copy.deepcopy(self.rows[cid])

    def all_lessons(self, fresh=False):
        if fresh or time.time() - self.lessons["at"] > 60:
            try:
                self.lessons = {"at": time.time(), "list": self.backend.list_lessons()}
            except Exception:
                self.lessons = {"at": time.time(), "list": self.lessons["list"]}
        return self.lessons["list"]


_SERVICE = {"mode": None, "it": None}


def service():
    if _SERVICE["mode"] != mode():
        _SERVICE.update(mode=mode(), it=Service())
    return _SERVICE["it"]


def who():
    from flask import session
    u = session.get("user")
    return (u.get("email") if isinstance(u, dict) else None) or "writer"


class NoCalls:
    """Claude for building a view: every answer comes from what is already saved, and a call is never
    made, so looking at a release costs nothing and changes nothing."""
    model = effort = "none"

    def ask(self, *a, **k):
        raise Unavailable("Not asked yet.")


# ------------------------------------------------------------------ the view: the release as the page shows it
FIELDS = [("artist", "Artist"), ("collab_with", "Collaboration with"), ("ordinal", "Which collaboration"), ("title_1", "Title"),
          ("artworks", "Works"), ("edition_phrase", "Edition phrase"), ("unit", "Unit"), ("mechanic", "Mechanic"),
          ("window", "Window"), ("launch_at", "Opens"), ("closes_at", "Closes"), ("handle", "Instagram"),
          ("x_handle", "X"), ("beneficiary", "In support of"), ("beneficiary_handle", "Its Instagram"),
          ("artist_voice", "The artist posts in"), ("made_at_mr", "Printed at Make-Ready"), ("quote", "The artist's words"),
          ("bio", "Bio")]


def _marked(segments, base, text, label):
    """Segments of `text`: words it shares with `base` keep base's source, and the rest are `label`."""
    from difflib import SequenceMatcher
    src_of, pos = [], 0
    for s in segments:
        src_of += [s["src"]] * len(s["text"])
        pos += len(s["text"])
    a = [(m.start(), m.end()) for m in P.TOKEN.finditer(base)]
    b = [(m.start(), m.end()) for m in P.TOKEN.finditer(text)]
    sm = SequenceMatcher(None, [base[s:e] for s, e in a], [text[s:e] for s, e in b], autojunk=False)
    label_of = [label] * len(text)
    for i, j, n in sm.get_matching_blocks():
        for k in range(n):
            (bs, be), (ts, te) = a[i + k], b[j + k]
            for c in range(ts, te):
                label_of[c] = src_of[bs] if bs < len(src_of) else "house"
    out = []
    for c, ch in enumerate(text):
        lab = label_of[c] if not ch.isspace() or c == 0 else (out[-1]["src"] if out else label)
        if out and out[-1]["src"] == lab:
            out[-1]["text"] += ch
        else:
            out.append({"text": ch, "src": lab})
    return out


def _simple(src):
    return "writer" if src.startswith("writer") else "detail" if src.startswith("detail") else src


def piece_view(state, entry, d, brief, voiced, src):
    text = RL.current(entry, d)
    writer = dict(P.writer_slots(brief), **({"hook_voiced": voiced} if voiced else {}))
    base = P.segments(d["template"], writer, P.detail_forms(brief))
    segs = _marked(base, d["template"], d["proposed"], "agent")
    if text != d["proposed"]:
        segs = _marked(segs, d["proposed"], text, "yours")
    kind = RL.kind_of(d["key"])
    findings = R.introduced(d["proposed"], text, kind, src) if entry.get("edit") else []
    sh = PL.BY_KEY[d["key"]]
    out = {"id": d["id"], "n": d["n"], "key": d["key"], "label": sh["label"], "family": sh["family"], "kind": kind,
           "rows": [{"id": r["id"], "channel": r["channel"].strip(), "name": r["name"], "live_date": r.get("live_date", "")[:10]}
                    for r in d["rows"]],
           "status": entry["status"], "text": text, "hash": PL.hash_text(text),
           "segments": [{"text": s["text"], "src": _simple(s["src"])} for s in segs],
           "changes": [{k: v for k, v in c.items() if k in ("kind", "why", "length", "target", "after")} for c in d["changes"]],
           "findings": findings, "waiting": d.get("waiting"), "edit": entry.get("edit"), "stale_edit": entry.get("stale_edit"),
           "proposed": d["proposed"] if entry.get("stale_edit") else None, "template": d["template"],
           "approved": {k: entry["approved"][k] for k in ("by", "at", "confirmed")} if entry.get("approved") else None,
           "previous": (entry.get("previous") or {}).get("text"), "thread": entry.get("thread", [])}
    if kind == "tweet":
        st1 = RL.v1(state)
        artist = sh["family"] == "artist-twitter"
        floor = R.tweet_floor(st1["facts"], st1["blocks"], d["template"], artist)
        out["x_len"] = R.x_len(text)
        out["target"] = list(R.tweet_target(floor))
    return out


def details_view(state):
    """The details a section at a time: which are confirmed, which one the writer is on, and the one
    thing to ask for next (the first detail still missing from that section)."""
    done = set(state.get("details_done") or [])
    secs = D.sections(state["facts"], state.get("details_kept"))
    for s in secs:
        s["done"] = s["key"] in done or state.get("stage") != "details"
    cur = next((s for s in secs if not s["done"]), None)
    ask = None
    if cur and cur["missing"]:
        key = cur["missing"][0]
        ask = {"key": key, "question": D.question(key, state["facts"]),
               "stand_in": str(D.tidy(state["facts"]).get(key) or "").strip()}       # "TBC", which the writer may leave for now
    return {"sections": secs, "current": cur["key"] if cur else None, "ask": ask, "missing": [k for s in secs for k in s["missing"]]}


def view(svc, state, build=True):
    """The release as the page shows it. With build, the plan's pieces are worked out again from the
    saved answers, with no call to Claude."""
    f = D.tidy(state["facts"])
    v = {k: state.get(k) for k in ("rev", "stage", "campaign", "page", "versions", "chosen", "email", "email_from",
                                    "email_done", "debrief", "show_all", "written_at", "lead")}
    v["facts"] = f
    v["fields"] = [{"key": k, "label": lab, "value": f.get(k, "")} for k, lab in FIELDS]
    v["details"] = details_view(state)
    v["thread"] = state.get("thread", [])[-60:]
    v["log"] = state.get("log", [])[-30:]
    v["blocks"] = RL.blocks(state)
    if v["email"]:
        src = RL.sources(state)
        framed = D.opener_framed(f, v["blocks"], state.get("lead", 0))
        v["email_checks"] = {k: RL.R.check_email_part(k, v["blocks"][k], f, v["blocks"], src, framed)
                             for k in v["blocks"] if v["blocks"][k] or k != "qualifier"}
    v["built_at"] = state.get("built_at")
    if build and state.get("built_at"):
        rows = svc.plan_rows(state["campaign"]["id"])
        visible = PL.visible(rows, state.get("show_all"))
        v["rows_note"] = {"rows": len(rows), "visible": len(visible),
                          "unticked": not state.get("show_all") and any(r.get("needs_copy") is not None for r in rows) and not visible}
        st = copy.deepcopy(state)
        proposed, placements = RL.build(st, rows, NoCalls(), svc.all_lessons(), parallel=False)
        from bridge import brief_from_state
        brief = brief_from_state(RL.v1(st, rows))
        src = RL.sources(st)
        voiced = (st.get("memo") or {}).get("voiced", {}).get("text")
        by_id = {e["id"]: e for e in st["pieces"]}
        v["pieces"] = [piece_view(st, by_id[d["id"]], d, brief, voiced, src) for d in proposed]
        v["yours"] = [{"id": p["row"]["id"], "channel": p["row"]["channel"].strip(), "name": p["row"]["name"],
                       "status": p["status"], "choices": p["choices"], "key": p["key"]}
                      for p in placements if p["status"] != "placed"]
        tw = RL.to_write(st, rows)
        by_row = {r["id"]: r for r in rows}
        v["write"] = {"write": len(tw["write"]), "same": len(tw["same"]), "unapproved": len(tw["unapproved"]),
                      "kept": [{"id": rid, "channel": by_row[rid]["channel"].strip(), "name": by_row[rid]["name"],
                                "copy": by_row[rid]["copy"]} for rid in tw["kept"]]}
        v["counts"] = {"pieces": len(v["pieces"]), "approved": sum(p["status"] == "approved" for p in v["pieces"])}
    return v


# ------------------------------------------------------------------ the actions
STEP_ACTIONS = {
    "details": {"details.confirm": "Confirm the details and go on to the product descriptions"},
    "descriptions": {"versions.suggest": "Write three versions of the email from the details and descriptions"},
    "versions": {"versions.more": "Three more versions", "versions.like": "One more version, to a stated angle",
                 "versions.own": "Write the email yourself instead"},
    "email": {"email.done": "Finish the email"},
    "debrief": {"debrief.done": "Finish the debrief and go on to the plan"},
    "plan": {"piece.approve": "Approve this piece and go to the next", "piece.edit": "Edit this piece",
             "plan.index": "Show every piece in the plan", "piece.back": "Go back to the piece before"},
    "done": {},
}


class ActError(Exception):
    def __init__(self, message, status=400, **extra):
        super().__init__(message)
        self.status, self.extra = status, extra


def _version_list(state, new, start):
    for i, v in enumerate(new):
        n = start + i
        v["id"] = f"v{n + 1}"
        v["label"] = chr(ord("A") + n) if n < 26 else str(n + 1)
    state["versions"] = state.get("versions", []) + new


def apply(svc, state, action, args, who_, say=lambda s: None):
    """One action on the state, in place; returns anything extra the page should know."""
    cid = state["campaign"]["id"]
    w = RL.where(state)
    lessons = svc.all_lessons()
    if action == "details.set":
        fields = {k: v for k, v in (args.get("fields") or {}).items() if (k in D.DEFAULT_FACTS and k not in D.HOUSE_KEYS) or k.startswith("title_")}
        state["facts"] = D.tidy({**state["facts"], **fields})
        RL.log(state, who_, "details", fields=sorted(fields))
    elif action == "details.read":
        reply = (args.get("reply") or "").strip()
        if not reply:
            raise ActError("Nothing to read.")
        dv = details_view(state)
        ask, sec = dv["ask"], dv["current"]
        thread = state.setdefault("thread", [])
        if ask:                                  # what was asked, kept beside its answer
            thread.append({"who": "agent", "text": ask["question"], "at": RL.now(), "stage": "details", "section": sec, "kind": "ask"})
        thread.append({"who": "me", "text": reply, "at": RL.now(), "stage": "details", "section": sec})
        say("Reading what you wrote…")
        out = A.read_details(svc.claude, reply, state["facts"], asked=ask["key"] if ask else None)
        state["facts"] = D.tidy({**state["facts"], **out["fields"]})
        if out["unclear"] or not out["fields"]:
            text = ("I wasn't sure about this: " + "; ".join(f"“{u.strip().rstrip('.')}”" for u in out["unclear"]) + "."
                    if out["unclear"] else "I couldn't find a detail in that.")
            thread.append({"who": "agent", "text": text + " Say it another way, or change it in the form.",
                           "at": RL.now(), "stage": "details", "section": sec, "kind": "unclear"})
        RL.log(state, who_, "details read", fields=sorted(out["fields"]))
        return {"read": out}
    elif action == "details.confirm":
        sec = args.get("section")
        if not sec:                              # every section at once, as before the details were sectioned
            state["stage"] = "descriptions"
        else:
            dv = details_view(state)
            s = next((x for x in dv["sections"] if x["key"] == sec), None)
            if s is None:
                raise ActError("There is no such section.")
            if s["missing"]:
                raise ActError("Still to give: " + ", ".join(D.label(k) for k in s["missing"]) + ".")
            done = state.setdefault("details_done", [])
            if sec not in done:
                done.append(sec)
            RL.log(state, who_, "details confirmed", section=sec)
            if all(x["key"] in done for x in dv["sections"]):
                state["stage"] = "descriptions"
    elif action == "restart":
        # The conversation from the top: the details as the campaign in Notion gives them now, and nothing
        # of what was said, chosen, edited or approved. The plan in Notion is not touched, and V2 still
        # knows which of its rows it wrote, so it doesn't take them for someone else's copy.
        camp = svc.backend.campaign(cid)
        if not camp:
            raise ActError("There is no such campaign.", 404)
        wrote = state.get("wrote") or {}
        for k in [k for k in state if k not in ("rev", "v", "savedAt", "savedBy")]:
            del state[k]
        state.update(RL.new_state(camp))
        state["wrote"] = wrote
        RL.log(state, who_, "restarted")
    elif action == "details.keep":            # a stand-in the writer leaves for now: asked about, never a wall
        dv = details_view(state)
        ask, sec = dv["ask"], dv["current"]
        if not ask or ask["key"] != args.get("key") or not ask["stand_in"]:
            raise ActError("There is nothing here to leave as it is.")
        state.setdefault("details_kept", []).append(ask["key"])
        state.setdefault("thread", []).extend([
            {"who": "agent", "text": ask["question"], "at": RL.now(), "stage": "details", "section": sec, "kind": "ask"},
            {"who": "me", "text": f"Leave it as {ask['stand_in']} for now.", "at": RL.now(), "stage": "details", "section": sec}])
        RL.log(state, who_, "details kept", fields=[ask["key"]])
    elif action == "details.reopen":
        if state["stage"] != "details":
            raise ActError("The details are confirmed. Change one by telling me what to change.")
        state["details_done"] = [k for k in state.get("details_done") or [] if k != args.get("section")]
    elif action == "pages.set":
        pg = args.get("page") or {}
        state["page"] = {"description": (pg.get("description") or "").strip(), "medium": (pg.get("medium") or "").strip(),
                         "more": [{"description": (m.get("description") or "").strip(), "medium": (m.get("medium") or "").strip()}
                                  for m in pg.get("more") or []]}
        RL.log(state, who_, "pages")
    elif action in ("versions.suggest", "versions.more", "versions.like"):
        if not RL.pages_text(state).strip():
            raise ActError("Paste the product descriptions first: the versions are written from them.")
        n = 1 if action == "versions.like" else 3
        say("Reading the product descriptions…")
        say(f"Writing {'a version' if n == 1 else 'three versions'} of the email…")
        avoid = [v["angle"] for v in state.get("versions", [])] if action != "versions.suggest" else []
        out = A.suggest_versions(svc.claude, state["facts"], RL.pages_text(state), n=n, angle=args.get("angle"),
                                 avoid=avoid, lessons=L.notes(lessons, **w, row_kind="email"))
        say("Checking them against the rules…")
        if action == "versions.suggest":
            state["versions"] = []
        _version_list(state, out["versions"], len(state.get("versions", [])))
        state["stage"] = "versions"
        RL.log(state, "agent", "versions", n=len(out["versions"]), dropped=len(out["dropped"]))
        return {"dropped": len(out["dropped"])}
    elif action == "versions.choose":
        vid = args.get("id")
        v = next((v for v in state.get("versions", []) if v["id"] == vid), None)
        if vid != "own" and not v:
            raise ActError("There is no such version.")
        parts = ({"opener": v["opener"] if v["shape"] != "classic" else "", "qualifier": v["qualifier"], "hook": v["hook"],
                  "making": v["making"], **{f"card_{i + 1}": c for i, c in enumerate(v["cards"])}} if v else {})
        state.update(chosen=vid, email=dict(parts), email_from=dict(parts), stage="email", email_done=None, debrief=[])
        RL.log(state, who_, "chose", version=vid)
    elif action == "email.set":
        before = RL.blocks(state)
        parts = {k: str(t) for k, t in (args.get("parts") or {}).items() if k in RL.EMAIL_PARTS or k.startswith("card_")}
        state["email"] = {**state.get("email", {}), **parts}
        for k, t in parts.items():
            if (before.get(k) or "") != t:
                RL.log(state, who_, "email edit", part=k, diff=RL.diff(before.get(k, ""), t))
    elif action == "email.done":
        b, f = RL.blocks(state), state["facts"]
        src = RL.sources(state)
        framed = D.opener_framed(f, b, state.get("lead", 0))
        broken = [dict(x, part=k) for k in b for x in R.blocking(R.check_email_part(k, b[k], f, b, src, framed))
                  if b[k] or k not in ("qualifier", "opener")]
        if broken and not {x["rule"] for x in broken} <= set(args.get("confirm") or []):
            raise ActError("Your email breaks " + ("a rule" if len(broken) == 1 else f"{len(broken)} rules") + ": finish it again to say you mean it.",
                           409, findings=broken)
        state["email_done"] = {"by": who_, "at": RL.now(), "confirmed": sorted({x["rule"] for x in broken})}
        frm = state.get("email_from") or {}
        changes = [{"part": k, "was": frm.get(k, ""), "now": b.get(k, "")} for k in b
                   if (frm.get(k) or "").strip() != (b.get(k) or "").strip() and (frm.get(k) or b.get(k))]
        state["debrief"] = [dict(c, reason=None, question=None, status="open", lesson=None, draft=None) for c in changes]
        state["stage"] = "debrief" if changes and state.get("chosen") != "own" else "plan"
        if state["stage"] == "debrief":
            say("Looking at what you changed…")
            for c, e in zip(state["debrief"], A.explain_changes(svc.claude, changes, f"THE ARTIST: {D.tidy(f)['artist']}")):
                c.update(reason=e["reason"], question=e["question"])
        RL.log(state, who_, "email done", changes=len(changes))
    elif action in ("debrief.answer", "debrief.skip"):
        i = int(args.get("i", -1))
        if not 0 <= i < len(state.get("debrief", [])):
            raise ActError("There is no such change.")
        c = state["debrief"][i]
        if action == "debrief.skip":
            c["status"] = "skipped"
        else:
            c.update(reason=(args.get("reason") or "").strip() or c.get("reason"), status="answered")
            say("Drafting a lesson from your reason…")
            c["draft"] = A.propose_lesson(svc.claude, c, c["reason"], D.tidy(state["facts"])["artist"])
        RL.log(state, who_, action, change=i)
    elif action in ("lesson.keep", "lesson.drop"):
        i = int(args.get("i", -1))
        c = state["debrief"][i]
        if action == "lesson.keep":
            draft = c.get("draft") or {}
            text = (args.get("text") or draft.get("text") or "").strip()
            if not text or R.blocking(R.style(text)):
                raise ActError("A lesson is one plain sentence, within the house's rules.")
            saved = svc.backend.save_lesson(L.new(text, reach=args.get("reach") or "artist", artist=w["artist"], release=cid,
                                                  mechanic=draft.get("mechanic", ""), row_kind=draft.get("row_kind", ""),
                                                  source=f"{c['part']}: “{c['was'][:120]}” to “{c['now'][:120]}”, because {c.get('reason') or ''}",
                                                  added_by=who_))
            svc.all_lessons(fresh=True)
            c["lesson"] = saved["id"]
        c["draft"] = None
        RL.log(state, who_, action, change=i)
    elif action == "debrief.done":
        state["stage"] = "plan"
    elif action in ("plan.build", "plan.show_all", "row.place"):
        if action == "plan.show_all":
            state["show_all"] = bool(args.get("on"))
        if action == "row.place":
            state.setdefault("shapes", {})[args["row"]] = args.get("shape") or ""
            RL.log(state, who_, "placed", row=args["row"], shape=args.get("shape") or "")
            if args.get("lesson") and args.get("shape"):
                row = next((r for r in svc.plan_rows(cid) if r["id"] == args["row"]), {})
                svc.backend.save_lesson(L.new(f"“{row.get('name')}” on {row.get('channel', '').strip()} is the {PL.BY_KEY[args['shape']]['label']}.",
                                              kind="placing", reach="every", channel=row.get("channel", ""), name=row.get("name", ""),
                                              shape=args["shape"], source="Placed by hand", added_by=who_))
                svc.all_lessons(fresh=True)
        rows = svc.plan_rows(cid, fresh=action == "plan.build")
        say(f"Placing the plan's {len(PL.visible(rows, state.get('show_all')))} rows…")
        say("Writing what needs Claude: tweets too long for X, the artist's first person…")
        RL.build(state, rows, svc.claude, lessons)
        state["built_at"] = RL.now()
        state["stage"] = "plan" if state["stage"] != "done" else "done"
        say("Checking every piece against the rules…")
    elif action in ("piece.approve", "piece.edit", "piece.choose", "piece.put_back"):
        rows = svc.plan_rows(cid)
        proposed, _ = RL.build(state, rows, NoCalls(), lessons, parallel=False)
        try:
            if action == "piece.approve":
                RL.approve(state, proposed, args["id"], args.get("hash", ""), who_, args.get("confirm") or ())
            elif action == "piece.edit":
                RL.edit(state, proposed, args["id"], args.get("text", ""), who_)
            elif action == "piece.choose":
                RL.choose(state, proposed, args["id"], args.get("which"), who_)
            else:
                RL.put_back(state, proposed, args["id"], args.get("to"), who_)
        except RL.NeedsConfirmation as e:
            raise ActError(str(e), 409, findings=e.findings)
        except RL.ActionError as e:
            raise ActError(str(e))
    elif action == "row.keep":
        state.setdefault("keep", {})[args["row"]] = bool(args.get("keep"))
    elif action == "write.go":
        say("Reading the plan's rows again…")
        rows = svc.plan_rows(cid, fresh=True)
        say("Writing the approved pieces into Copy…")
        out = RL.write(state, rows, svc.backend, who_)
        svc.rows.pop(cid, None)
        state["stage"] = "done"
        return {"written": len(out["written"]), "failed": out["failed"], "kept": len(out["kept"]), "same": len(out["same"])}
    elif action == "say":
        text = (args.get("text") or "").strip()[:2000]
        if not text:
            raise ActError("Nothing to send.")
        state.setdefault("thread", []).append({"who": "me", "text": text, "at": RL.now(), "stage": state["stage"]})
        step = state["stage"]
        actions = STEP_ACTIONS.get(step, {})
        context = f"THE RELEASE: {D.tidy(state['facts'])['artist']}, {D.tidy(state['facts'])['title_1']}."
        if args.get("piece"):
            pv = next((p for p in view(svc, state).get("pieces", []) if p["id"] == args["piece"]), None)
            if pv:
                context += (f"\n\nTHE PIECE ({pv['label']}, {pv['rows'][0]['channel']}):\n{pv['text']}\n\nWHAT THE AGENT CHANGED:\n"
                            + ("\n".join(f"- {c['kind']}: {c['why']}" for c in pv["changes"]) or "- nothing"))
        out = A.route_message(svc.claude, text, step, actions, context)
        state["thread"].append({"who": "agent", "text": out["answer"], "at": RL.now(), "stage": step,
                                "kind": out["kind"], "action": out["action"], "detail": out["detail"]})
        state["thread"] = state["thread"][-60:]
        return {"routed": out}
    else:
        raise ActError(f"No such action: {action}.")
    return {}


LONG = {"details.read", "versions.suggest", "versions.more", "versions.like", "email.done", "debrief.answer",
        "plan.build", "plan.show_all", "row.place", "write.go", "say"}


def _act(cid, body, say=lambda s: None, who_="writer"):
    svc = service()
    action, args, rev = body.get("action"), body.get("args") or {}, body.get("rev")
    if not isinstance(rev, int):
        raise ActError("Every action carries the revision it was made on.")
    extra = {}

    def fn(state):
        extra.update(apply(svc, state, action, args, who_, say) or {})
    state, _ = svc.store.change(cid, rev, fn, who_)
    return {"view": view(svc, state), **extra}


def _error(e):
    if isinstance(e, Conflict):
        return {"error": str(e), "conflict": True, "rev": e.current}, 409
    if isinstance(e, ActError):
        return {"error": str(e), **e.extra}, e.status
    if isinstance(e, (StoreError, ClaudeError, notion.NotionError)):
        return {"error": str(e)}, 502 if not isinstance(e, StoreError) else 409
    raise e


# ------------------------------------------------------------------ the API
@bp.get("/api/v2/settings")
def api_settings():
    return jsonify(settings())


@bp.get("/api/v2/campaigns")
def api_campaigns():
    svc = service()
    try:
        camps = svc.backend.list_campaigns()
    except notion.NotionError as e:
        return jsonify(error=str(e)), 502
    today = RL.now()[:10]
    out = []
    for c in camps:
        launch = D.notion_date((c.get("dates") or {}).get("launch", ""))[:10]
        out.append({"id": c["id"], "name": c["name"], "launch": launch,
                    "group": "writing" if c["id"] in svc.store.cache else "next" if launch >= today else "written"})
    out.sort(key=lambda c: (c["group"] != "writing", c["launch"] if c["group"] == "next" else "~" + c["launch"]))
    return jsonify(campaigns=out)


@bp.get("/api/v2/c/<cid>")
def api_release(cid):
    svc = service()
    try:
        state = svc.store.get(cid)
    except StoreError as e:
        return jsonify(error=str(e)), 409
    if state is None:
        camp = svc.backend.campaign(cid)
        if not camp:
            return jsonify(error="There is no such campaign."), 404
        return jsonify(view=None, campaign=camp)
    return jsonify(view=view(svc, state))


@bp.post("/api/v2/c/<cid>/open")
def api_open(cid):
    svc = service()
    camp = svc.backend.campaign(cid)
    if not camp:
        return jsonify(error="There is no such campaign."), 404
    try:
        state = svc.store.create(cid, RL.new_state(camp), who())
    except StoreError as e:
        return jsonify(error=str(e)), 409
    return jsonify(view=view(svc, state))


@bp.post("/api/v2/c/<cid>/act")
def api_act(cid):
    """One quick action, as JSON."""
    body = request.get_json(force=True) or {}
    try:
        return jsonify(_act(cid, body, who_=who()))
    except Exception as e:
        payload, status = _error(e)
        return jsonify(payload), status


@bp.post("/api/v2/c/<cid>/run")
def api_run(cid):
    """A long action, streamed: status lines as it goes, then the view (event: done) or an error."""
    body = request.get_json(force=True) or {}
    who_ = who()
    q = queue.Queue()

    def work():
        try:
            q.put(("done", _act(cid, body, say=lambda s: q.put(("status", {"text": s})), who_=who_)))
        except Exception as e:
            try:
                payload, status = _error(e)
            except Exception as unexpected:      # pragma: no cover
                payload, status = {"error": f"The server hit an error it did not expect ({type(unexpected).__name__})."}, 500
            q.put(("error", dict(payload, status=status)))

    threading.Thread(target=work, daemon=True).start()

    def events():
        while True:
            try:
                kind, data = q.get(timeout=15)
            except queue.Empty:
                yield ": ping\n\n"
                continue
            yield f"event: {kind}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
            if kind in ("done", "error"):
                return
    return Response(events(), mimetype="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@bp.get("/api/v2/lessons")
def api_lessons():
    return jsonify(lessons=service().all_lessons(fresh=True))


@bp.post("/api/v2/lessons")
def api_lesson_save():
    """A lesson added by hand, switched off or on, or reworded, with who did it recorded."""
    body = request.get_json(force=True) or {}
    svc = service()
    if body.get("id"):
        x = next((x for x in svc.all_lessons(fresh=True) if x["id"] == body["id"]), None)
        if not x:
            return jsonify(error="There is no such lesson."), 404
        x.update({k: body[k] for k in ("text", "in_use", "reach") if k in body})
        x["source"] = (x.get("source") or "") + f" Changed by {who()} on {RL.now()[:10]}."
    else:
        x = L.new(body.get("text", ""), reach=body.get("reach") or "artist", artist=body.get("artist", ""),
                  source="Added by hand", added_by=who())
    if not x["text"].strip() or R.blocking(R.style(x["text"])):
        return jsonify(error="A lesson is one plain sentence, within the house's rules."), 400
    saved = svc.backend.save_lesson(x)
    svc.all_lessons(fresh=True)
    return jsonify(lesson=saved)


@bp.get("/api/v2/fake/writes")
def api_fake_writes():
    """In fake mode only: every row the fake Notion was asked to write, for the end-to-end test."""
    if mode() != "fake":
        abort(404)
    return jsonify(writes=[{"id": rid, "text": text} for rid, text in service().backend.writes])
