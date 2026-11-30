"""The tweet eval: does Claude's rewrite come out short?

    python tools/eval_tweets.py                      # the live eval; needs the Anthropic key (see v2/claude.py)
    python tools/eval_tweets.py --fake               # the same run on the fake Claude, to test the plumbing
    python tools/eval_tweets.py --samples 3 --models claude-fable-5-2:high,claude-opus-5-5:medium

For each of the nine sample briefs, the brand's and the artist's announcement tweets are rendered as
V2 renders them and, where they run over X's limit, rewritten by V2's skill on each model, several
samples each. V1's own prompt on V1's model is the baseline: one attempt, no target, as V1 runs today.
Each draft is measured as X counts it and held to the checklist. The bar from the plan:
none over 280; none over 240 where the tweet's floor allows; at least four in five inside their
target; every checklist item kept. The report is written as markdown to --out (default: stdout).
"""
import argparse
import concurrent.futures
import json
import pathlib
import re
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bridge import brief_from_state, split_set   # noqa: E402
from render import render                        # noqa: E402
from validate import x_len                       # noqa: E402
from v2 import agent as A                        # noqa: E402
from v2 import details as D                      # noqa: E402
from v2 import rules as R                        # noqa: E402
from v2.claude import Claude, ClaudeError        # noqa: E402

sys.path.insert(0, str(ROOT / "tools"))
from make_fixtures import state_from_brief       # noqa: E402

V1 = "claude-fable-5-1:high"
PRICES = {"claude-fable-5-2": (8, 40), "claude-opus-5-5": (4, 20), "claude-fable-5-1": (10, 50)}   # $ per million in, out


def cases():
    """Every announcement tweet over X's limit, brand and artist, across the nine briefs."""
    out = []
    for path in sorted((ROOT / "briefs").glob("*.yaml")):
        st = state_from_brief(path.stem)
        brief = brief_from_state(st)
        tweets = [("brand", i["text"]) for i in split_set("twitter-set", render(brief, "twitter-set")) if i["name"] == "announce"]
        tweets += [("artist", i["text"]) for i in split_set("artist-set", render(brief, "artist-set"))
                   if i["name"] == "announce" and i.get("kind") == "tweet"]
        for who, text in tweets:
            if x_len(text) > R.X_LIMIT:
                out.append({"brief": path.stem, "who": who, "orig": text, "state": st,
                            "sources": R.Sources(st["facts"], "", "", brief)})
    return out


def v1_prompt(case):
    """V1's own rewrite prompt (rewritePrompt, copy-generator.html 1738), for the baseline."""
    f, d = D.tidy(case["state"]["facts"]), D.derived(case["state"]["facts"], case["state"]["blocks"])
    first = not f["artist_voice"].startswith("third")
    artist_x = f"{f['artist']} (@{f['x_handle']})" if f["x_handle"] else f["artist"]
    titles = f"the {f['series_name']} series" if d["series"] else ", ".join(f"‘{t}’" for t in d["card_titles"])
    act = (f"that it is a draw closing on {d['close_date']} at {d['close_time']}" if d["draw"]
           else f"that it launches on {d['launch_date']} at {d['launch_time']} for {f['window']}")
    who = ((f'It is the artist\'s own tweet, in the first person ("my collaboration with Avant Arte"), Avant Arte named and not tagged.'
            if first else "It is posted by the artist's studio or estate, in the third person, Avant Arte named and not tagged.")
           if case["who"] == "artist" else "It is Avant Arte's own tweet.")
    lead = R.tweet_lead(case["orig"])
    return (f"You are rewriting one tweet for Avant Arte, a publisher of limited edition artworks, so that it fits X's limit of 280 "
            f"characters, a link counting as 23. As it stands it runs to {x_len(case['orig'])}. Write it whole, as a tweet reads, not as "
            f"the longer text with pieces cut out. {who}\n\nTHE TWEET AS IT STANDS:\n{case['orig']}\n\nIT MUST STILL SAY, in two lines "
            f"with a blank line between:\n1. One full sentence{f' that begins “{lead}”, exactly as the tweet as written begins,' if lead else ''} "
            f"naming {titles}, {f['edition_phrase']}, by {artist_x}{f', in support of ' + f['beneficiary'] if f['beneficiary'] else ''}, with "
            "one idea from the hook joined into that same sentence as a relative clause or a closing clause after a comma. Never put the "
            "idea in a sentence of its own, and never as a participle phrase standing alone: that reads as a caption.\n"
            f"2. How to act: {act}, ending with this link exactly as given: {f['link']}\n\nRULES: every fact as given, none added and none "
            f"dropped. After the first mention the artist is {d['surname']}. British spelling. The dash is a spaced en dash, one at most; "
            "never an em dash. No exclamation marks and no rhetorical questions. Under 280 characters with the link counted as 23.")


def run_one(claude, case, v1):
    """One sample: V2's skill, or V1's prompt with one attempt and no target."""
    st, artist = case["state"], case["who"] == "artist"
    if v1:
        answer = claude.ask("rewrite_tweet_v1", "You write tweets for Avant Arte.", v1_prompt(case), A.TWEET_SCHEMA)
        tweet = D.fix_dashes(str(answer.get("tweet") or "").strip())
        return {"tweet": tweet, "length": x_len(tweet), "attempts": 1,
                "findings": R.check_rewrite(tweet, st["facts"], st["blocks"], case["orig"], case["sources"], artist)}
    return A.rewrite_tweet(claude, case["orig"], st["facts"], st["blocks"], case["sources"], artist)


def score(case, out):
    st, artist = case["state"], case["who"] == "artist"
    floor = R.tweet_floor(st["facts"], st["blocks"], case["orig"], artist)
    low, high, ceiling = R.tweet_target(floor)
    tweet = out.get("tweet") or (out.get("drafts") or [{}])[-1].get("tweet") or ""
    n = x_len(tweet)
    missed = [c["text"] for c in R.tweet_checklist(tweet, st["facts"], st["blocks"], case["orig"], artist) if c["need"] and not c["ok"]]
    return {"length": n, "floor": floor, "band": (low, high), "ceiling": ceiling, "in_band": low <= n <= high,
            "over_ceiling": n > ceiling, "over_x": n > R.X_LIMIT, "missed": missed, "shown": out.get("tweet") is not None,
            "attempts": out.get("attempts", 1), "tweet": tweet}


def fake_claude():
    """A fake Claude that writes each tweet from its must-haves, to test the plumbing, not Claude."""
    from v2.fakes import FakeClaude

    def write(user):
        must = re.findall(r"^- (.*)$", user, re.M)
        work = next((m[10:-1] for m in must if m.startswith("The work: ")), "the work")
        edition = next((m[13:-1] for m in must if m.startswith("The edition: ")), "a new limited edition print")
        artist = next((m[12:-1] for m in must if m.startswith("The artist: ")), "the artist")
        act = next((m for m in must if m.startswith("How to act: ")), "")
        link = act.rsplit(" ", 1)[-1] if act else "https://avantarte.com"
        date = re.search(r"(?:on|closing on) (\d{1,2} [A-Z][a-z]+)", act)
        lead = re.search(r"It begins “([^”]+)”", user)
        return {"tweet": f"{lead[1] if lead else 'Announcing'} {work}, {edition} by {artist}, which is new.\n\n"
                         f"{'Closes' if 'draw' in act else 'Launches'} {date[1] if date else ''}: {link}"}
    return FakeClaude(defaults={"rewrite_tweet": write, "rewrite_tweet_v1": write})


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--models", default="claude-fable-5-2:high,claude-opus-5-5:medium")
    ap.add_argument("--samples", type=int, default=3)
    ap.add_argument("--no-baseline", action="store_true")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    runs = [(m, False) for m in args.models.split(",") if m] + ([] if args.no_baseline else [(V1, True)])
    all_cases = cases()
    rows, summary = [], {}
    for spec, v1 in runs:
        model, _, effort = spec.partition(":")
        claude = fake_claude() if args.fake else Claude(model=model, effort=effort or None)
        jobs = [(c, s) for c in all_cases for s in range(args.samples)]
        t0 = time.time()
        with concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
            futures = {pool.submit(run_one, claude, c, v1): (c, s) for c, s in jobs}
            results = []
            for fut in concurrent.futures.as_completed(futures):
                c, s = futures[fut]
                try:
                    results.append((c, s, score(c, fut.result()), None))
                except ClaudeError as e:
                    results.append((c, s, None, str(e)))
        label = f"{model} ({effort or 'default'}){' · V1 prompt' if v1 else ''}"
        ok = [r for _, _, r, err in results if r]
        spent = getattr(claude, "spent", [])
        tin, tout = sum(x[1] for x in spent), sum(x[2] for x in spent)
        price = PRICES.get(model, (0, 0))
        summary[label] = {
            "drafts": len(results), "errors": sum(1 for *_, err in results if err),
            "in_band": sum(r["in_band"] for r in ok), "over_ceiling": sum(r["over_ceiling"] for r in ok),
            "over_x": sum(r["over_x"] for r in ok), "missed_checklist": sum(bool(r["missed"]) for r in ok),
            "shown": sum(r["shown"] for r in ok), "mean_length": round(sum(r["length"] for r in ok) / max(1, len(ok))),
            "seconds": round(time.time() - t0), "cost_usd": round((tin * price[0] + tout * price[1]) / 1e6, 2),
        }
        for c, s, r, err in sorted(results, key=lambda x: (x[0]["brief"], x[0]["who"], x[1])):
            rows.append((label, c["brief"], c["who"], s, r, err))
    lines = ["# Tweet rewrite eval", "", f"{len(all_cases)} tweets over X's limit, {args.samples} samples each.", "",
             "| run | drafts | in band | over ceiling | over 280 | checklist missed | shown | mean length | cost |",
             "|---|---|---|---|---|---|---|---|---|"]
    for label, s in summary.items():
        lines.append(f"| {label} | {s['drafts']} | {s['in_band']} | {s['over_ceiling']} | {s['over_x']} | "
                     f"{s['missed_checklist']} | {s['shown']} | {s['mean_length']} | ${s['cost_usd']} |")
    lines += ["", "## Every draft", "", "| run | brief | whose | sample | length | band | ceiling | attempts | missed |", "|---|---|---|---|---|---|---|---|---|"]
    for label, brief, who, s, r, err in rows:
        if err:
            lines.append(f"| {label} | {brief} | {who} | {s} | error: {err} | | | | |")
        else:
            lines.append(f"| {label} | {brief} | {who} | {s} | {r['length']} | {r['band'][0]}–{r['band'][1]} | {r['ceiling']} | "
                         f"{r['attempts']} | {'; '.join(r['missed'])} |")
    report = "\n".join(lines) + "\n"
    if args.out:
        pathlib.Path(args.out).write_text(report, encoding="utf-8")
        (pathlib.Path(args.out).with_suffix(".json")).write_text(json.dumps(
            {"summary": summary, "drafts": [{"run": l, "brief": b, "who": w, "sample": s, "result": r, "error": e}
                                            for l, b, w, s, r, e in rows]}, ensure_ascii=False, indent=1), encoding="utf-8")
    else:
        print(report)


if __name__ == "__main__":
    main()
