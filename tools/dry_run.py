"""A real campaign through V2 from the details to Write, reading the live Notion and writing nothing.

    python tools/dry_run.py "Man Ray - 2027 LE"            # with Claude: needs the Anthropic key
    python tools/dry_run.py "Man Ray - 2027 LE" --fake     # with the fake Claude, no key

Needs NOTION_TOKEN and NOTION_DATABASE_ID, as the app does. It runs V2's own API in this process with
V2_DRY_RUN=1, so every write (V2's state, lessons, the plan's rows) is kept in memory: nothing is
written to Notion, whatever happens. On the way it fills any missing detail with a placeholder, uses
the product page from data/ if the Storyblok export has one, takes the first version, changes one
word of its story so the debrief has something to ask about, keeps no lesson, approves every piece
that can be approved, and presses Write. It prints what a person should read: the versions, every
change the agent made (the tweets rewritten, with their lengths and targets, and the story in the
first person), what was left waiting and why, and how long each step took.
"""
import argparse
import csv
import json
import os
import pathlib
import sys
import time

os.environ["V2_DRY_RUN"] = "1"                 # before anything is imported: this tool never writes to Notion
os.environ.pop("V2_FAKES", None)
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def page_for(name):
    """The first product page in the Storyblok export whose tag starts with the campaign's artist."""
    artist = name.split(" - ")[0].strip().lower()
    for r in csv.DictReader(open(ROOT / "data" / "storyblok-product-pages.csv", encoding="utf-8")):
        if r["subscriptionTag"].lower().startswith(artist) and r["description"].strip():
            return {"description": r["description"].strip(), "medium": r["mediumDescription"].strip(), "more": []}
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("campaign", help="the campaign's name in Notion, or its start")
    ap.add_argument("--fake", action="store_true", help="the fake Claude's answers instead of Claude's")
    args = ap.parse_args()
    from v2.claude import api_key
    if args.fake:
        os.environ["V2_FAKE_CLAUDE"] = "1"
    elif not api_key():
        sys.exit("No Anthropic key (ANTHROPIC_API_KEY, or V2_ANTHROPIC_API_KEY in a Claude Code cloud session): "
                 "run with --fake, or where the key is set.")
    import notion
    import app as app_module
    from v2 import mode
    assert mode() == "dry-run", "this tool only ever runs as a dry run"
    client = app_module.app.test_client()

    hits = [c for c in notion.search_campaigns(args.campaign) if c["name"].lower().startswith(args.campaign.lower())]
    if not hits:
        sys.exit(f"No campaign starts with {args.campaign!r}.")
    camp = hits[0]
    cid = camp["id"]
    print(f"# Dry run: {camp['name']}\n\nClaude: {'the fake' if args.fake else os.environ.get('CLAUDE_MODEL_V2') or 'the default model'}. "
          "Notion is read, never written.\n")
    state = {"rev": None}
    timings = []

    def step(label, action, a=None, run=False):
        t0 = time.time()
        r = client.post(f"/api/v2/c/{cid}/{'run' if run else 'act'}", json={"rev": state["rev"], "action": action, "args": a or {}})
        if run:
            kind, body = None, None
            for block in r.data.decode().split("\n\n"):
                lines = dict(x.split(": ", 1) for x in block.splitlines() if ": " in x and not x.startswith(":"))
                if "event" in lines:
                    kind, body = lines["event"], json.loads(lines["data"])
            if kind != "done":
                raise SystemExit(f"{label} failed: {body}")
        else:
            body = r.get_json()
            if r.status_code != 200:
                raise SystemExit(f"{label} failed ({r.status_code}): {body}")
        state["rev"] = body["view"]["rev"]
        timings.append((label, time.time() - t0))
        return body

    v = client.post(f"/api/v2/c/{cid}/open").get_json()["view"]
    state["rev"] = v["rev"]
    f = v["facts"]
    fill = {k: f[k] or placeholder for k, placeholder in (("edition_phrase", "a new limited edition print"),
                                                          ("link", "https://avantarte.com/dry-run"), ("handle", "dryrun"))}
    step("details", "details.set", {"fields": fill})
    step("details confirmed", "details.confirm")
    page = page_for(camp["name"]) or {"description": f"{f['artist']} presents a new work, printed by hand in a small edition.",
                                      "medium": "Silkscreen print on paper.", "more": []}
    step("product page", "pages.set", {"page": page})
    v = step("versions", "versions.suggest", run=True)["view"]
    print(f"## The versions ({len(v['versions'])})\n")
    for x in v["versions"]:
        print(f"{x['label']}, {x['angle']} ({x['shape']})\n- opener: {x['opener']}\n- story: {x['hook']}\n- production: {x['making']}\n"
              + "".join(f"- card: {c}\n" for c in x["cards"]))
    if not v["versions"]:
        raise SystemExit("No version passed the rules.")
    v = step("version chosen", "versions.choose", {"id": v["versions"][0]["id"]})["view"]
    words = v["email"]["hook"].split()
    if len(words) > 3:
        words[2] = words[2] + ","                 # one small change, so the debrief has one thing to ask about
        step("email edited", "email.set", {"parts": {"hook": " ".join(words)}})
    v = step("email done", "email.done", {"confirm": ["banned", "style", "name", "number", "lifted", "long-sentence", "we"]}, run=True)["view"]
    for i, c in enumerate(v.get("debrief") or []):
        print(f"## The debrief\n\nThe change: “{c['was'][:80]}…” → “{c['now'][:80]}…”\nThe agent: {c['reason'] or c['question']}\n")
        v = step("debrief answered", "debrief.answer", {"i": i, "reason": "A comma reads better there."}, run=True)["view"]
        print(f"The lesson it proposed: {(v['debrief'][i].get('draft') or {}).get('text')}\n")
        step("lesson dropped", "lesson.drop", {"i": i})
    if v["stage"] == "debrief":
        step("debrief done", "debrief.done")
    v = step("plan built", "plan.build", run=True)["view"]
    if v.get("rows_note", {}).get("unticked"):
        v = step("every row shown", "plan.show_all", {"on": True}, run=True)["view"]
    pieces = v.get("pieces") or []
    print(f"## The plan\n\n{len(pieces)} pieces, {len(v.get('yours') or [])} rows left to the writer.\n")
    for p in pieces:
        for c in p["changes"]:
            extra = f" ({c.get('length')} as X counts it; target {c['target'][0]}–{c['target'][1]})" if c["kind"] == "rewrite" else ""
            print(f"- {p['n']}. {p['label']} on {p['rows'][0]['channel']}: {c['kind']}{extra}\n  {p['text'].replace(chr(10), ' / ')}")
        if p["waiting"]:
            print(f"- {p['n']}. {p['label']} on {p['rows'][0]['channel']} is WAITING ({p['waiting']['kind']}): "
                  + "; ".join(x["message"] for x in p["waiting"]["findings"]))
    for p in pieces:
        if p["status"] != "approved" and not p["waiting"] and not p["stale_edit"]:
            v = step(f"approved {p['n']}", "piece.approve", {"id": p["id"], "hash": p["hash"]})["view"]
    out = step("written (in memory)", "write.go", run=True)
    print(f"\n## Write, in memory\n\n{out['written']} rows written, {out['same']} already holding their text, "
          f"{out['kept']} keeping copy someone else wrote, {len(out['failed'])} failed.\n")
    slow = sorted(timings, key=lambda t: -t[1])[:6]
    print("## The slowest steps\n\n" + "\n".join(f"- {label}: {sec:.1f}s" for label, sec in slow))


if __name__ == "__main__":
    main()
