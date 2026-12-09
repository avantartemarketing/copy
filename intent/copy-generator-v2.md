# Intent: Copy Generator V2
Author: Tom Lloyd. Status: design approved, Version B; build plan approved and V2 built, merged to main on 30 November 2026 at his word (copy-generator-v2.plan.md). Date: 2026-11-27, updated 2026-11-30.

From 9 December 2026 V2 is the standard version: it opens at `/`, V1 is kept at `/v1`, and the `/v2/...` addresses redirect to the same place without the `/v2`.

## Problem
In V1 the writer writes the announcement email "in three isolated blocks" rather than as an
email. Copy reaches the comms plan through fixed shapes guessed from each row's name, and
nothing a writer teaches the tool on one release carries to the next.

What this costs today, in time per release or in copy corrected afterwards in Notion, has not
been said. It is the first open question.

## Proposed outcome
Tom's description of V2, recorded as his proposal rather than as a settled design. It is
"designed from scratch" and "based on V1", and it "uses an agent to put copy in the right place
in the comms plan".

1. The inputs are always the details, the product descriptions and the announcement email.
2. The writer writes the announcement email "in the email format", guided to the structure as
   it is now: opener, story, production.
3. Once the details and the product descriptions are in, the agent can suggest a few versions
   of the email. The writer picks one to work with and edits it. When the edit is done, the
   agent asks for feedback on its draft and for the reasons changes were made, "so it can learn
   for the future".
4. The agent takes these inputs and generates the rest of the comms plan, following the same
   rules as V1. It "should never fully rewrite something", but it can tweak the copy: to make
   it make more sense, to avoid repetition, to change "the artist" to "I", to get the tweets
   within the necessary length.
5. The writer reviews the proposed plan and can edit it. Any edits are recorded, and if the
   agent does not know why an edit was made, it asks.
6. The interface "will feel quite different from how it currently is" and can borrow from the
   BI Dashboard's.

Decided while reviewing the mock, between 27 and 30 November 2026. The mock is the design canvas
"Copy Generator V2: every screen" in Tom's claude.ai artifacts,
https://claude.ai/artifact/38kXUevUrwjhp9CmpqtEry, which is private until he shares it.

7. Of the two versions drawn, one screen per step or one conversation, "I like B", the one
   "structured around a chat flow with the agent, with a clean chat interface from start to end".
8. On the plan inside that conversation: "you need the user to be able to review each piece of
   comms and approve. and they need to be able to navigate back to previous bits of comms too."
9. Asked whether the pieces that come straight from the templates could be approved a phase at
   a time instead: "yes approve one by one".
10. Asked whether Version B, with its fifth row for the plan, is the design to build from: "yes".
11. On tweets, where the mock had only cut and joined the writer's words: "I still think Claude
    needs to rewrite. But often the rewrite it does is too long."
12. On what the agent learns: "shared", one set for every writer.

## Affected users and systems
- The writers who produce a release's copy, and whoever reviews it.
- The comms plan and the campaigns database in Notion, which V1 reads and writes.
- V1's templates, rules and checks, which V2 keeps, and the Render service V1 runs on.
- Claude, called from the server, as the agent.
- The BI Dashboard, as the reference for the interface.

## Constraints
- "It should follow the same rules as the current V1."
- "The rules the agent has to operate within should be quite strict."
- The agent never fully rewrites a piece of copy. It tweaks. The one exception is a tweet too
  long for X, which Claude writes again whole, and which has to come out short.
- The inputs are fixed at three: the details, the product descriptions, the announcement email.
- Every edit a person makes to the proposed plan is recorded.
- Every piece of comms is reviewed and approved one by one, and any earlier piece can be
  reached again.

## Open questions
1. What prompted V2: what does V1 cost a writer today, and what would show, a month in, that
   V2 had worked?
2. Answered: shared by every writer (item 12). Still open: who can correct a lesson.
3. Answered: the tweet is the exception, and its rewrite must be shorter (item 11).
4. How firmly is the email held to opener, story, production? Can a writer add or merge
   paragraphs, and what should happen further down the plan when they do?
5. Do the card lines count as part of the announcement email the writer writes, as in V1?
6. Does V2 replace V1 at the same address once it is ready, or run beside it for a while, and
   do drafts saved by V1 need to open in V2?
7. Who writes and who reviews: one person per campaign, or several at once?
8. Assumed out of scope unless said otherwise: sending anything to HubSpot, the post-purchase
   emails, and plan rows V1 has no shape for (stories, partner posts, deep dives, paid social).
