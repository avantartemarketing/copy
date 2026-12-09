# Copy Generator

Writes a release's comms copy from its details, its product pages and the writer's own words, and
puts it into the comms plan in Notion. V2 is the standard version: a conversation with an agent at `/`
(`v2/`, `tool/v2/`); what was asked for is in `intent/copy-generator-v2.md` and how it is built in
`intent/copy-generator-v2.plan.md`. V1, the previous version, is kept at `/v1` (one file,
`tool/copy-generator.html`). The code still calls them V1 and V2; the tool itself is just Copy Generator.

## Commands
- Set up: `python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt`
- Check everything: `./check.sh` (exits non-zero on any failure): pytest, then the browser test in
  `tests/e2e/v2.cjs`, which starts its own server in fake mode. Healthy output ends:
  ```
  256 passed in 24s
  e2e: ok (33 rows written, 46 left to the writer, 28 pieces approved)
  check: ok
  ```
- Run locally: `.venv/bin/python app.py`, then http://127.0.0.1:8000 for V2 and `/v1` for V1.
  `V2_FAKES=1` runs V2 on the releases in `tests/fixtures/` with no keys; `V2_DRY_RUN=1` reads the
  real Notion and keeps every write in memory.
- Render a sample brief: `.venv/bin/python render.py briefs/<slug>.yaml all`
- The tweet eval (live, costs money, needs `ANTHROPIC_API_KEY`): `.venv/bin/python tools/eval_tweets.py --out eval.md`;
  `--fake` runs the same plumbing on the fake Claude.
- A real campaign end to end, writing nothing to Notion: `.venv/bin/python tools/dry_run.py "<campaign name>"`
  (needs `NOTION_TOKEN` and `NOTION_DATABASE_ID`; `--fake` for the fake Claude).
- Rebuild the fixtures: `.venv/bin/python tools/make_fixtures.py states`, and `rows`, which reads
  Notion and never writes.

## Architecture
- `render.py` turns a brief into copy with the templates in `templates/`; `validate.py` checks it;
  `bridge.py` turns the page's state into a brief and splits rendered sets into items; `notion.py`
  reads and writes Notion.
- `app.py` serves V1 at `/v1` and its API under `/api/`, and mounts V2's blueprint (`v2/`: pages at `/`,
  `/c/<id>/<name>`, `/learned` and `/rules`, assets under `/v2/assets/`, API under `/api/v2/`). An address
  from when V2 lived under `/v2` is redirected to the same place without the `/v2`.
- V2: the agent proposes, the code decides. Claude is called only from `v2/claude.py`; the rules,
  the placing of rows and the provenance of every word are plain code.
- Deployed on Render from `main` (`render.yaml`; `gunicorn.conf.py` runs one process of sixteen
  threads, which V2's per-release lock relies on).

## Conventions
- V2 never edits `render.py`, `bridge.py` or `validate.py`. `tests/test_golden.py` renders the nine
  briefs in `briefs/` and fails on any change to V1's copy in `out/`.
- Nothing in tests or local runs writes to the live Notion plan: use `V2_FAKES=1` or `V2_DRY_RUN=1`.
- House style in all copy: British spelling, a spaced en dash, no exclamation marks
  (`docs/02-voice-and-negatives.md`). The team's copy toolkit is `docs/07-copy-toolkit.md`: V2 holds what
  the agent writes to its vocabulary (`rules.toolkit`), and the templates' own lines, which are V1's
  copy, still differ from it in the ways that file lists.

## Things Claude gets wrong
- `validate.check_email` checks tweets and captions only under their `[TWEET]` and `[CAPTION]`
  markers, which `bridge.split_set` removes: check a split piece by its row's channel.
- `validate.facts` leaves out the writer's own words (its `BOUNDED_KEYS`), so on its own it flags a
  name only the writer gave.
- Notion's campaign dates arrive as text, sometimes a Python dict's repr: take the first YYYY-MM-DD.
- Python here may be newer than Render's 3.11: no syntax newer than 3.11.
- Preact 11's `render` adds to what's in the container; `tool/v2/app.js` empties it first.
- A Claude Code cloud session never sees `ANTHROPIC_API_KEY`, even when its environment sets it:
  give the key there as `V2_ANTHROPIC_API_KEY`, which `v2/claude.py` reads after it.
- A tweet's rewrite is asked only for what `rules.tweet_checklist` needs of that tweet, and
  `rules.tweet_floor` counts the same list (the time only where `rules.tweet_needs_time` finds room).
  Ask for more in `agent.tweet_brief` and a crowded tweet can't reach its target: offer it under
  "ONLY IF IT FITS" instead.
- V2 never asks the writer for the link, the advisor, the early access code or the framing offer
  (`details.HOUSE_KEYS`): the copy carries a stand-in (`[link]`, Sam, 000-000, `[framing code]`). Count a
  tweet with `rules.x_len`, which counts `[link]` as the 23 a link takes; `validate.x_len` counts it as 6.
- V2's conversation moves: a turn the agent hasn't said before is written out a few words at a time
  (`util.js` `Say`), and a press shows its words before the server answers. A browser test must wait for
  `[data-busy]`, `[role=status]` and `[data-typing]` to go, as `tests/e2e/v2.cjs`'s `idle` does.
- The canvas CSS puts an email zone's labels outside it absolutely, so `.zone .er .x` needs `grid-column: 2`.
