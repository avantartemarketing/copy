# Plan: Copy Generator V2 (from intent/copy-generator-v2.md, 30 November 2026)

From 9 December 2026 V2 is the standard version: it opens at `/`, V1 is kept at `/v1`, and the `/v2/...` addresses below redirect to the same place without the `/v2`.

## Context
V1 has the writer fill three isolated blocks, places copy into the comms plan by shapes guessed from
row names, and learns nothing between releases. V2 was designed on the canvas "Copy Generator V2:
every screen" (Version B, rows 1, 2 and 5, with the Rules and Learned boards) and approved on 30
November. It is one conversation with an agent:
- The writer gives the details and the product descriptions, picks one of three email versions, and
  edits it as an email.
- A debrief turns the writer's reasons for their edits into lessons shared by every writer.
- The agent proposes the rest of the plan, tweaking within strict rules. The writer reviews and
  approves every piece one at a time, and can go back to any earlier one.
- Every edit is recorded and asked about, and a person writes the rows into Notion.
- A tweet too long for X is rewritten whole by Claude, and must come out short.

## The shape of V2
1. **The agent proposes, the code decides.** Every Claude output passes Python checks before the
   writer sees it. The server holds the rules, not the page, because V1's server re-checks nothing
   on its way to Notion (see the section on V1's page below).
   - Approval re-runs every check on the exact text.
   - Write takes piece ids, never text. It writes the text the server stored when each piece was
     approved.
   - No Claude call can approve, write to Notion or reword a house line, because none is given a way
     to.
2. **V1's engine is reused untouched.** V2 builds the state V1's page sends (`facts`, `blocks`,
   `page`, `dates`, `opener`) and calls `bridge.brief_from_state`, `render.render` and
   `bridge.split_set` as they are. `render.py`, `bridge.py` and `validate.py` aren't edited, and
   `notion.py` changes only as listed under Files. V2 is mounted at `/v2`, beside V1 at `/`.
3. **The agent is a fixed set of narrow skills.** Each is one Claude call answering in a JSON schema
   (`output_config.format`). An answer that fails a check goes back with the finding named (once; a
   tweet's rewrite, up to three times since 1 December); if it still fails, it is never shown.
   - `read_details`: the writer's reply turned into detail fields, played back for confirmation.
   - `suggest_versions` and `version_like`: three emails (opener, story, production, card lines),
     or one written to a stated angle, from the product descriptions and the details only.
   - `explain_changes`: for each change the writer made, to a draft or a piece, the reason if it can
     be seen, or else the question to ask.
   - `propose_lesson`: a lesson drawn from an edit and its reason, for the writer to keep, reword or
     drop.
   - `voice`: the writer's story and production line in the artist's first person.
   - `rewrite_tweet`: a tweet over X's limit, written again whole and short (the target is under
     Risks).
   - `answer`: a question about the current piece or step, answered from the state and the rules.
     It changes nothing. Any change it suggests comes back as a button for one of the step's actions.
   - `route_message`: whatever the writer types, mapped to one of the current step's actions (listed
     below), to `answer`, or to a refusal that says who can change the rule. Built as one call that
     also writes the answer, so a question costs one call, not two.

   Placing rows, grouping identical rows, finding repetition and sense problems, and every check are
   done in code, not by Claude.
4. **The server keeps the state, in Notion.**
   - **What it holds.** A new text property, "Copy generator V2", on the campaign page holds:
     - the details, the product descriptions, the email versions and the final email;
     - the debrief and the placements;
     - every piece, with its status, its approved text, and who approved it and when;
     - the edit log, and the short exchanges typed in the composer.

     The thread is drawn from this state, not stored.
   - **How changes are applied.** Gunicorn runs one process with sixteen threads. A lock per campaign
     serialises every change, and the state is cached in memory and written through to Notion, one
     save per action.
   - **Revisions.** Each save carries a revision number. An action sent from an older revision is
     refused ("this release changed in another window"), where V1 lets the later save win silently.
     A revision the cache doesn't know makes it read Notion again, and a draft that fails to load is
     never replaced by a blank one.
   - **In the browser.** Actions go one at a time, and the page moves on at once. A refused action
     puts the piece back with the reason.
   - **Kept apart from V1.** V2 writes its property itself, not through `notion.save_draft`, which
     would mark the campaign as holding a V1 draft (`note_draft`, notion.py 260).
5. **The front end needs no build step.** It uses Preact and htm, vendored as ES modules and served
   by Flask, and is styled with the canvas's CSS, which carries the BI dashboard's tokens. The long
   steps (the versions and the plan) stream status lines over the POST that runs them, read with a
   fetch reader as the BI agent does (`web/src/agentChat.js` there). Everything else is plain JSON.
6. **The model is one variable.** `CLAUDE_MODEL_V2` comes with server-side refusal fallback
   (`fallbacks: "default"`, beta `server-side-fallback-2026-07-01`). Effort is set explicitly,
   because the two candidates default differently: Fable 5.2 to high, Opus 5.5 to medium. V1 keeps
   `CLAUDE_MODEL`.

## What blocks the agent's output
`validate.py` falls short for V2 in three ways:
- It reports most findings as warnings.
- Its tweet and caption rules run only under `[TWEET]` and `[CAPTION]` markers, which `split_set`
  removes, so on its own it passes a split tweet of any length.
- `validate.facts` leaves out the writer's own words, so it would flag a tweak that reuses a name only
  the writer gave.

`v2/rules.py` therefore sets each rule's severity itself, runs each rule by the row's channel, and
accepts facts from the details, the product pages and the writer's email.
- **Blocks anything Claude wrote or tweaked:**
  - a banned phrase (`validate.BANNED`'s 89, which already hold all of the page's 39);
  - US spelling, an em dash, or an exclamation or question mark;
  - a number or a capitalised name that is in none of those sources;
  - ten words in a row from a product page;
  - a tweet that is over 280 or lacks a checklist item;
  - a caption without "link in bio", or with a URL;
  - a tweak beyond its limits on the Rules board.
- **Shown, never blocking:** the overused words, length against the house medians, and a possible
  split word.
- **A writer's own edit** runs the same checks and is never blocked. Approving it with a check failing
  takes a second press that names the check, and the log records it.

## Provenance: whose words are where
The design greys the house's and the details' words, shows the writer's in black, and marks every
change the agent made. The tweak validators need the same map, since voice and sense may touch only
the writer's words, and a house line may only lose a second mention.

V2 aligns each finished piece against its sources (`v2/provenance.py`). The spike tried rendering
twice with placeholders, and dropped it: templates branch on what a slot says ("in support of" is left
out when the story already names the beneficiary), so a placeholder changes the house's text too.
- Each detail's written forms (a title in quotes, "30 April", "14:00 UK time", "@handle") are found
  first, by search.
- Each of the writer's slots is then found as runs of its words in order, so a slot cut to its first
  sentence is still found, and a word a filter put inside it ("our" before "printmakers") is left
  between two runs as the house's. A run must start where the slot starts and reach the end of its
  first sentence, or cover most of it, and hold three words no detail explains. Runs are taken
  biggest first, so two slots that share a phrase can't take each other's words.
- The agent's changes are word diffs between the templated text and the tweaked text.

It is checked against the templates themselves: for every slot of the nine briefs and the three
fixtures, blanking the slot and rendering again removes every word attributed to it, and leaves none
of the writer's words grey. A slot written only in detail values, such as a qualifier that just lists
titles, reads as those details, by design.

## What the writer can do at each step
These are the API's actions and the boards' buttons, and they are all that `route_message` can map to.
- **Details:** confirm what was read from the campaign in Notion and correct any field. That means its
  name, its dates, TL or LE, and the defaults V1 derives from them.
- **Product descriptions:** paste or replace each work's page.
- **Versions:** three versions, three more, one to a stated angle, pick one, or "I'll write it
  myself".
- **Email:** edit the opener, story, production and card lines, then say it's done.
- **Debrief:** for each change, one at a time, give the reason or skip it. Keep, reword or drop the
  lesson it proposes, and choose how far it reaches.
- **Plan:**
  - approve, or edit;
  - put back the text you approved, or the template's text;
  - make a tweet shorter, or place a row by hand;
  - ask about a piece;
  - go to any piece, or go back to where you were.
- **Write:** keep or replace each row holding copy someone else wrote, then write, or not yet. A piece
  edited after Write needs approving and writing again.

Changing the details or the email after pieces are approved renders the plan again, and the agent says
which pieces need approving again.
- A piece whose text is unchanged keeps its approval.
- A writer's edit is kept where the templated text under it is unchanged. Otherwise it is shown beside
  the new text, for the writer to choose.
- An approved tweet rewrite is kept if its source is unchanged, or if it still meets the checklist
  (V1's `carry`, 1780-1789). Otherwise it is written again, with the old one shown.

## Lessons
Lessons live in one Notion database, shared by every writer.
- **Fields:** Lesson; Kind (writing or placing); Reach (this release, this artist, every release);
  Artist; the mechanic and row kind it applies to; Source (an edit and its reason, or added by hand);
  Added by; In use; Used, counted at Write rather than on every call.
- **Reach.** A lesson starts at "this artist" unless the writer widens it, because who may correct a
  shared lesson is still open (intent question 2).
- **How each kind is used.** Writing lessons reach the prompts as notes that can never loosen a check.
  A placing lesson, such as "Available Now on Twitter is the Now live tweet", is stored as a row-name
  pattern and a shape, which the placer reads before it guesses.
- **The Learned board.** "Waiting for a reason" lists edits whose reason was skipped. "The examples
  it writes from" are three past announcement emails, chosen by hand and shown to
  `suggest_versions`.

## What V1's page does that V2 must do on the server
V1's server re-checks nothing on the way to Notion:
- The page picks the rows and builds their text.
- `/api/notion/write` writes whatever it is sent.
- Claude's tweet rewrites never reach `validate.py`.
- `/api/claude` forwards any prompt and returns the answer unchecked.

V2 adds no endpoint that forwards a prompt. It checks every Claude answer against its schema, and
ports the page's rules to Python, each with a test. Line numbers below are in
`tool/copy-generator.html`.
- **Into `v2/rules.py`**, the parts of `checks()` that `validate.py` lacks:
  - an empty opener, story or production line (713);
  - a blank qualifier where the frame ends on the edition phrase (717);
  - "we" or "our" in the story, production or card lines (725);
  - the opener rules: the full name, "limited edition", both of two works or none of three or more
    named, one sentence ending in a full stop, and no "[…]" left (730-738);
  - a qualifier naming the beneficiary, and a framed opener over 28 words or carrying the
    beneficiary clause (764-769);
  - a cap of 45 words on the production line and 30 on a card line, where the server's only cap is 70
    (773);
  - the Make-Ready rules (774-775);
  - "limited edition" on several cards, and two cards the same (778-779);
  - the page's proper-noun list (664), which differs from `validate.py`'s (49). `v2/rules.py` uses the
    two together.

  Also ported into it:
  - the lift check (`lifted`, 1312);
  - the tweet checklist (`tweetLead`, `tweetFacts`, `jobOK`, `tweetStyle`, 1699-1736), now run by the
    server on the rewrite itself;
  - the voice checks (`voiceFacts`, 1684-1691).
- **Into `v2/details.py`:**
  - the normalisers (`fixDashes`, 1657; single-line fields, 912-942);
  - the defaults from the campaign's name and dates (`prefillFromName`, 2105; `prefillDates`, 2113),
    computed in UK time rather than the browser's;
  - the opener frames (`LEADS`, `openerFrame`, 470-481, and the parts of `D()`, 390, that they use).
    A version can then open on a house frame word for word, while an opener Claude writes is held to
    the opener rules.
- **Into `v2/plan.py`:**
  - the plan's shapes, with `planItems` (2248-2330): `FAMILY`, `SHAPES`, `guessShape`, `rowShape`,
    and `visibleRows` (2302-2307). That last one leaves out scheduling rows and, where the plan
    marks rows "Needs copy", keeps only those;
  - placing a row by hand (2364-2388);
  - `planDates` (2332), which gives the render its send dates;
  - keep or replace (`keepOf`, `toolWrote`, `rowSame`, 2321-2323), with `hashText` and `normText`
    (2319-2320) ported bit for bit: 32-bit FNV-1a over code points, trimmed as JavaScript trims,
    U+FEFF included. Rows that V1 wrote, which V1's draft marks, then count as the tool's copy
    rather than someone else's.
- **Into `v2/prompts/`:** the page's own prompts (`voicePrompt`, 1672; `rewritePrompt`, 1738),
  alongside `prompts/slot-contract.md` and `docs/02-voice-and-negatives.md`.
- **Not ported:** the page's own assembly of the copy, and its parity check against the server
  (1563-1613). V2 renders only on the server, so there is nothing to compare.

## Files that change
**New on the server**, as a Flask blueprint:
- `v2/__init__.py`.
- `v2/routes.py`: the API under `/api/v2/` and the pages under `/v2/`.
- `v2/rules.py`, `v2/details.py`, `v2/provenance.py`, `v2/tweaks.py` (the repetition and sense
  detectors) and `v2/plan.py`.
- `v2/agent.py` and `v2/prompts/*.md`.
- `v2/claude.py`: the one place that calls Anthropic. It handles structured output, fallback,
  refusal and `max_tokens`, sets a timeout, and logs timings, never the copy.
- `v2/store.py`: the state, its lock, cache and revision; `v2/backends.py`: Notion live, as a dry
  run, or the fake, behind one face.
- `v2/release.py`: the release's state and what each of the writer's actions does to it (build the
  plan, approve, edit, choose, put back, write).
- `v2/lessons.py`.
- `v2/fakes.py`: a fake Claude and a fake Notion. It also provides a dry-run mode that reads the real
  Notion and stubs every write, V2's own saves included.

**New in the front end**, `tool/v2/`:
- `index.html`, with an import map for the vendored modules.
- `app.js`: the routes (`/v2`, `/v2/c/<id>/<name>`, `/v2/learned`, `/v2/rules`), the shell, and a
  release's conversation; `stages.js` (details to debrief), `review.js` (the plan's review and
  Write), `pages.js` (Learned and Rules), `util.js` (what they share). Grouped by stage rather than
  one file per element, since each stage's cards are only used there.
- `api.js`: one reader for every call and the queue of actions.
- `css/`: the canvas's `ui.css` and `chat.css`, and `v2.css` for what the boards styled inline.
- `vendor/`: Preact 11.2.0, its hooks and htm 3.1.1, pinned and unchanged.

**New proof:**
- `tests/` (pytest).
- `tests/fixtures/`: Perry (TL, timed, one work), Ligon (LE, a draw, two works) and Dalí (LE, a
  draw, three works). Each has its campaign and plan rows as Notion returns them, captured with reads
  only, and its details and product pages in V1's draft format, built from `briefs/` and `data/`;
  `tools/make_fixtures.py` rebuilds them. Canned Claude answers sit beside the tests that use them.
- `tests/e2e/v2.cjs`: a Node script on the `playwright` library already installed here. It reads
  what reached the fake Notion from `/api/v2/fake/writes`, which answers only in fake mode.
- `tools/eval_tweets.py`.
- `check.sh`, `requirements-dev.txt` and `CLAUDE.md`.

**Changed:**
- `app.py`: registers the blueprint, and its health check reports V2's settings.
- `notion.py`:
  - the draft property's name becomes a parameter;
  - V1's campaign list stops fetching the V2 property (`filter_properties`);
  - a retry when Notion answers 429, after its Retry-After. Notion allows about three requests a
    second.
- `gunicorn.conf.py`: taken from the unmerged branch, set to one process of sixteen threads.
- `render.yaml` and `.env.example`: `CLAUDE_MODEL_V2`, `NOTION_LESSONS_DATABASE_ID`,
  `NOTION_PROP_STATE_V2` and `V2_DRY_RUN`.
- `README.md`.

## Order of work
Riskiest first. Every step ends with `./check.sh` passing and a commit on `claude/stoic-cori-d0bkdo`.
Nothing reaches `main`, and so Render, until Tom says.

0. **Groundwork.**
   - Merge the two server fixes from `claude/friendly-fermi-ozsxiz`, at one process.
   - Add `check.sh`, pytest and `CLAUDE.md`.
   - Add the golden test: the nine briefs in `briefs/`, rendered and compared with `out/`. All 32
     outputs matched today's templates when checked on 30 November.
   - Add `v2/fakes.py`, and the fixtures, captured from Notion with reads only.
1. **Provenance and the rules.**
   - The provenance spike on the nine briefs.
   - The ported checks, the severity rules, and the tweet checklist run by channel.
   - The tweak validators, exactly as the Rules board words them:
     - Voice swaps "the artist", the surname, and "his", "her" or "their" for I, me or my, with the
       verb agreeing, and nothing else.
     - Repetition drops the second mention of the same thing, or swaps a repeated title for "it": one
       clause at most, and never the first mention.
     - Sense swaps a pointing word ("Here", "This", "It") that has lost the line it leaned on for what
       it points to: four words at most, from the details or the email.
   - The repetition and sense detectors, defined in code and measured on the nine briefs: how often
     each fires, with every firing read. Measured on 30 November: on the nine briefs and the three
     fixtures, neither fires on any piece V2 places, once an email's labelled lines and bullet lists
     are left out of "prose". V1's story was written to stand alone; V2's, written in an email after
     the opener, is likely to lean on it ("It reimagines…"), and the tests cover those cases.
2. **The tweet rewrite and its eval**, the one open risk Tom named. It runs as soon as an API key is
   in place; steps 3 and 4 go ahead until then.
   - The prompt gives the target as a number of characters.
   - The server counts with `validate.x_len`, because a model can't count characters.
   - A draft over the target, or one that breaks a rule, goes back with every draft so far, its
     count and what was wrong: up to four drafts in all since 1 December (two before).
   - Since 1 December the message asks only for what the checklist needs of that tweet, and the
     floor counts the same list: the list under Risks, and the time wherever the must-haves, the
     time and forty characters for the idea come in under 240 (14 of the 18 sample tweets). The
     time on a more crowded tweet, how long the release is on sale, and an edition line that
     doesn't say "limited edition" are offered, to use only if they fit.

   `tools/eval_tweets.py` rewrites the brand and artist announcement tweets of all nine briefs, three
   samples each, on `claude-fable-5-2` and `claude-opus-5-5` at pinned effort, with V1's
   `claude-fable-5-1` as the baseline. The bar:
   - none over 280;
   - none over 240 where the floor allows;
   - at least four in five inside their target;
   - every checklist item kept.

   Measured on 30 November (`intent/eval-tweets-2026-11-30.md`), with two drafts and every tweet
   asked for its time and the release's own edition line: no run met the bar. `claude-fable-5-2` at
   high effort had 23 of 54 drafts cut off at the rewrite's 4,000-token cap, and all 31 that came
   back in band. `claude-opus-5-5` at medium had 44 of 54 in band and missed only on Robert Longo,
   whose brief asked for his series twice (in the title and in the edition line), "limited edition"
   and the draw's time, more than fits under 240: four drafts over 240 and five without "limited
   edition". V1's prompt on `claude-fable-5-1` averaged 270 characters, with every draft that came
   back over 240.

   Measured again on 1 December, on `claude-opus-5-5` at medium, after the two changes above
   (`intent/eval-tweets-2026-12-01.md`): 54 of 54 in band, none over 240, no checklist item
   dropped; 31 stood on the first draft, 22 on the second and one on the third; and the time was
   given on all 42 drafts that had to give it. `claude-fable-5-2` has not been measured again: its
   cut-offs are a matter of the 4,000-token cap, which is unchanged.
3. **The plan engine.** The mock counted 34 rows for Perry: 28 pieces to approve, two rows left to
   the writer, the writer's own email, nine rows changed by the agent, and three pairs of identical
   rows each approved once. Perry's plan in Notion now holds 82 rows, three of them scheduling and 47
   already written, so this step establishes the real counts from V1's shapes, records them in the
   tests, and says where they differ from the mock. The voice rows come from the fake Claude's canned
   answers. Established on 30 November: nothing in Perry's plan is ticked "Needs copy" (it is a past
   release), so it is read with every row shown: 79 rows, 33 placed into 28 pieces (five of them
   pairs of identical rows), two whose shape the templates don't make for a timed release, and 44
   left to the writer. Ligon and Dalí, which are ticked, place 12 of 18 rows into 11 pieces and 7
   of 10 into 6.

   It also covers the LE and draw fixtures, a row that two shapes fit (which becomes a question),
   and a row placed by hand.
4. **State and lessons.**
   - The store, with its lock, cache and revision, measured on Perry and on a seven-work state
     against Notion's cap. Measured on 30 November with every piece approved, then edited, and a
     long thread: Perry 28 of the 100 pieces a property holds, seven works with long product pages
     50, once the log keeps each edit's changed words rather than whole pieces.
   - The lessons database.
   - Rendering again after a change, as described above.
5. **A thin slice through the front end.** Open the campaign, give the inputs, pick a version,
   approve three pieces, and write to the fake Notion. It gives the API a consumer early, and puts
   something in front of Tom.
6. **The other skills**, each tested with the fake Claude: good answers, answers that fail a check,
   refusals, and a cut-off answer. Every schema is checked against what structured outputs accept.
7. **The API**, with every action above. Tests prove that nothing unapproved, or changed since
   approval, can be written. They also prove that Write re-reads the rows and keeps any row edited in
   Notion since planning.
8. **The front end, board by board** against the canvas:
   - the shell and home, with campaigns grouped as writing now, up next and written;
   - the details card, the versions, the email and the debrief;
   - the review: the piece card, receipts, the strip, the list of every piece, a piece reopened in
     place, and back to where you were;
   - writing, Learned and Rules.
9. **End to end.** Then one real campaign in dry-run mode, then, with Tom's yes, a merge to `main`,
   which puts V2 live at `/v2` beside V1.

## Risks
- **Tweets still too long, or a target some can't meet.**
  - A rewrite must keep the title or titles, the artist, "limited edition", the date, any beneficiary,
    and the link, which X counts as 23, and since 1 December the time wherever it leaves room for the
    idea (step 2). Estimated floors for the nine briefs run from about 115
    characters to 185 (Dalí, with three titles).
  - The 180-220 band holds for most releases, and for the rest moves up from the floor, with the gauge
    saying why.
  - A rewrite whose every draft breaks a rule can't fall back to the template, which is over 280, so the piece waits
    for the writer to make it shorter or edit it. Approval stays blocked over 280.
- **Checks too strict or too loose.** They are built from real examples. A tweak that fails twice
  falls back to the template's text with a note on the piece, never a silent change.
- **Lost updates.** One process, a lock per campaign, and a revision on every save. Tests cover
  doubled and interleaved approves, an approve during a stream, and a reload mid-review.
- **Notion load and slow presses.**
  - Each action costs one save, because the cache spares the read.
  - Lessons' uses are counted at Write.
  - V1's campaign list no longer fetches the V2 property, and a 429 is retried.
  - The browser moves on at once.
- **The draft outgrowing its property** (100 pieces of 2,000 characters). The draft holds state, not
  history. It is measured on a seven-work release, and split across properties if it nears the cap.
- **Waiting on Claude.** Each skill is one short call. The plan's Claude work is only the voice and
  tweet rewrites, run in parallel, and every wait shows what it is waiting for.
- **Changing V1 by accident.** `render.py`, `bridge.py` and `validate.py` aren't edited, and the
  golden test fails on any change to V1's copy. The `notion.py` changes have tests on the fake Notion.
- **Lessons drifting or overreaching.** A lesson comes only from a reason a person gave, or is added
  by hand. It starts with one artist, and can be switched off or reworded, with who did it recorded.
  It never loosens a check.

## Proof
- **`./check.sh`** runs pytest (provenance, rules, plan, store, the agent with the fake Claude, and
  the routes), the V1 golden test, and the end-to-end script. Besides each step's own tests, it checks
  that:
  - a split tweet over 280, and a caption with a URL, are caught;
  - an invented name, or ten lifted words, in Claude's output are blocked;
  - a rewrite whose every draft breaks a rule leaves approval blocked;
  - Enter in the composer sends a message and never approves;
  - one row of a grouped pair can be edited on its own;
  - V2's saves never mark a V1 draft.
- **The end-to-end script** drives a local server with the fake Claude and Notion through Perry:
  1. Open the campaign, confirm the details, and paste the pages.
  2. Take version B, edit it, and answer the debrief.
  3. Approve every piece one at a time (27, with the writer's own email already approved).
  4. Reopen piece 6 from the list, edit it, and approve it again.
  5. Go back to 13, finish, and write.

  It asserts the text of every row written, and that the rows left to the writer were not touched. Its healthy
  output goes in `CLAUDE.md`.
- **Screenshots** of each screen, beside its board on the canvas.
- **Live:** the tweet eval's report, then one real campaign end to end in dry-run mode, before V2 goes
  live. A first dry run, on 30 November, read five real upcoming campaigns' plans with the fake
  Claude (`V2_DRY_RUN=1 V2_FAKE_CLAUDE=1`) and wrote nothing to Notion: each placed 6 to 15 pieces
  and ran from the details to Write. On the four timed releases the ticked rows already held copy
  people wrote, so Write kept it all, as V1 would, until the writer says Replace; on Man Ray's draw
  it wrote 9 rows, in memory. The run with Claude waits for the key.

## Before building: Tom's decisions
1. Fold the two unmerged server fixes into this work, at one process? They fix V1 too, and would go
   live with V2.
2. The live tweet eval needs an Anthropic API key in this cloud environment's variables, which only a
   new or resumed session can read. Anthropic keys can't go in network secrets, and everyone using the
   environment could read the key.
3. In Notion: add a Text property "Copy generator V2" to the campaigns database. Then create the
   lessons database, with the fields under Lessons, connected to the "Campaign Dashboard"
   integration. Until then, V2 runs on the fake Notion, and the fixtures are captured with reads only.
   Done on 30 November at Tom's word: the property is on Campaigns, and "Copy Generator lessons"
   (428e6526-5ca2-81b3-b197-cfaae268636d) sits in Marketing Hub beside it, set on Render as
   NOTION_LESSONS_DATABASE_ID. The health check reports whether the live token reaches both.
4. The model. The eval runs `claude-fable-5-2` ($8 / $40 per million tokens in and out) and
   `claude-opus-5-5` ($4 / $20), with V1's `claude-fable-5-1` as the baseline, and Tom picks from the
   results.

Assumed unless Tom says otherwise:
- Since 1 December, at Tom's word, the details are confirmed a section at a time (the artist, the
  work, how it is sold and when, in support of), and what a section still needs is asked for in the
  conversation one thing at a time. What the writer types is read with the question it answers and
  kept beside it; what couldn't be placed is said back. A stand-in such as "TBC", which a campaign's
  name often carries for the title, is asked about like a blank, and the writer may leave it for now.
  A release of several works is asked for each title. An earlier section can be opened again until
  the last is confirmed.
- Since 9 December, at Tom's word: the team's copy toolkit (`docs/07-copy-toolkit.md`) is held to what
  the agent writes, a version of the email and a rewritten tweet, by `rules.toolkit`; a phrase the
  details themselves give is the writer's to keep. The templates' lines are not changed by it. A
  release's conversation can be started again from its head (the plan in Notion is not touched, and
  V2 still knows the rows it wrote). The line under the composer is gone.
- Since 2 December, at Tom's word, the conversation moves as Claude's does: what the writer sends is
  shown at once; a wait is a line that shimmers, and only once it is a wait; a line the agent hasn't
  said before is written out a few words at a time; a value an answer filled in is lit for a moment in
  its card; the page keeps to the newest turn until the writer scrolls up; and the composer stays at
  the foot of the window and grows with what is typed. A section's choices sit under its question.
- Since 1 December, at Tom's word, the writer is not asked for the release's link, who signs the
  early-access email, the early access code or the framing offer. The copy carries a stand-in for
  whoever builds or schedules the piece: tweets end with `[link]`, counted as the 23 characters a link
  takes; the code is 000-000; the email is signed Sam; and the framing sentence is always there, with
  `[framing code]` and 10%. A release that already held one of these keeps it. The two dates in the
  details form are date pickers.
- V2 lives at `/v2` beside V1, and drafts saved by V1 don't open in V2 (intent question 6).
- Every V2 release belongs to a campaign in Notion.
- The email keeps its three parts and the card lines, and a paragraph added inside a part stays in
  that part (questions 4 and 5).
- One writer at a time per campaign. A second writer's stale action is refused, not merged
  (question 7).
- Only the agent is held to the rules. A writer's own edit may break a check, with that second press.
- A tweet aims at 180-220 characters, higher only where its must-haves force it, and never over 280.
- Out of scope, as the intent lists: HubSpot, post-purchase emails, and rows with no shape.
