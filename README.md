# Modular release emails

A proposal, with a working proof of concept, for generating Avant Arte's release emails from
one brief per edition, with AI confined to a few named sentences under strict rules.

Built from the HubSpot export of 3,630 emails (September 2023 to September 2026). The
supporting analysis is in `docs/`, the proof of concept is `render.py` and `templates/`,
and `out/` holds two real campaigns re-rendered from a brief so you can compare them with
what was sent.

## The short version

1. Your emails are already modular. Every campaign sends the same sequence, every email
   has the same eight blocks, and a large share of the sentences are identical across
   campaigns. The team has been templating by hand, by cloning the last campaign.
2. Across a release, well under 10% of the words are written fresh. In the Robert Longo
   campaign rendered here, the four main emails total 863 words and 171 of them are new:
   the announcement hook, one technique sentence, the Early Access note, one card line and
   a subject line. The rest is house text, fixed sentences with names and dates dropped in,
   or reuse.
3. So the tool is mostly not an AI tool. It is a brief (the facts about the edition), a set
   of text templates that hold your locked copy, and a renderer that fills dates, names,
   counts and codes without ever getting them wrong. That alone removes most of the work
   and most of the errors.
4. AI, if you use it at all, fills three slots per release: the hook, the card lines and the
   subject hook. It gets the facts from the brief, eight of your own published examples of
   that slot, the banned list, a word cap, and it returns three candidates. A validator
   rejects anything that breaks a rule before a person sees it. A person picks or rewrites.
5. Start with zero AI. Phase 1 templates the post-purchase, last-chance, now-live and
   automated-flow emails, which have no free text at all. Phase 2 adds the announcement
   and early access with human-written slots. Phase 3 trials AI candidates for those slots
   against human-written ones.

## 1. What the archive shows

Details and counts are in `docs/01-email-taxonomy.md`. The points that matter for the design:

- **Two mechanics, two flows.** A limited edition allocated by draw (`_LE_`) runs Early
  Access → Announcement → Sustain → Last Chance → surveys → production updates. A
  time-limited edition (`_TL_`) runs Announcement → sign-up flow → Early Access → Now Live →
  Halfway → Last Chance → Edition Closed → Edition Number Confirmed → production updates.
  The sequence has not changed in eighteen months.
- **Eight blocks, always in the same order:** kicker, headline, body (three to five short
  paragraphs), CTA label, artwork cards, quote, footer tagline, and a sign-off in advisor
  emails. The export flattens HubSpot modules, and the skeleton is visible in every email.
- **The boilerplate is real and stable.** Some of the sentences that recur verbatim, with
  the number of distinct campaigns they appear in:

  | Sentence | Campaigns |
  |---|---|
  | If you have any questions, please don't hesitate to get in touch by replying to this email. | 70 |
  | This two-minute survey will guide our future collaborations and help us recommend the right artists and editions for your collection. | 57 |
  | Earlier orders will typically receive a lower edition number, with framed editions receiving lower edition numbers than unframed prints. | 47 |
  | Based on your order history and the artists you've expressed an interest in, I thought the edition would be a good fit for your collection. | 45 |
  | You can expect more updates along the way, but please don't hesitate to contact us if you have any questions. | 45 |
  | As soon as your order is on its way, you'll receive a separate email with tracking details and an estimated delivery date. | 40 |
  | Time-limited editions are available to purchase for a specified window of time – often 24 hours, 48 hours, or a week. | 20 |

- **The variation is in a few places.** The hook paragraph (who the artist is, why this
  work), the one-line artwork descriptions, the announcement subject, and the Early Access
  note. Everything else is a fixed sentence with slots: "Enter the draw for a chance to
  collect. Closes at 17:00 UK time on 29 September."
- **Hand-templating is leaking.** Twenty-five different formats for the dispatch window
  in 2026 post-purchase emails. Three different subject separators. Split words in sent
  copy (`o f Vote.org an d`, `A pril`, `1 5 September`). "Any Warhol" and "Amhed Mater" in
  subject lines. "Iconic" rising from 0.04 to 0.29 uses per email over three years.

## 2. Three kinds of text

Every sentence in a template is one of these, and the template says which.

| Kind | What it is | Who can change it | Example from the Longo announcement |
|---|---|---|---|
| **Locked** | Verbatim house text | Nobody, per release. Changing it is a pull request. | "Enter the draw for a chance to collect." |
| **Frame** | A fixed sentence with typed slots filled from the brief | The renderer, from the brief | "We're delighted to announce our latest collaboration with **Brooklyn-born artist Robert Longo** – **a new limited edition silkscreen print**." |
| **Menu** | A short list the human picks from | The human, from the list in `render.py` | Opener: delighted / proud / over the moon |
| **Bounded** | Free text under a contract: word cap, facts only, banned list | A human, or an AI plus the validator plus a human | "Longo is renowned for works that fiercely engage with social structures and mass media…" |
| **Verbatim** | Copied exactly from the brief | Nobody | The artist's quote; artwork titles |

Measured on the two rendered campaigns in `out/`:

| Email | Words | Bounded | Of which new for this release |
|---|---|---|---|
| Announcement (LE), Longo | 217 | 50% | all of it: hook, technique sentence, card line, subject |
| Early Access (LE), Longo | 299 | 27% | the note; the card line is reused |
| Last Chance (LE), Longo | 161 | 45% | nothing: hook and card line reused |
| Printing in progress, both variants | 186 | 0% | nothing |
| Now Live (TL), Crewdson | 188 | 56% | hook, card line, quote sentence |

The Sustain and deep-dive emails are the exception: they are editorial, 70% or more of the
words are bounded, and they should stay human-written. The tool can still supply their
frame and CTA.

## 3. The brief

One file (or one form) per release. The principle is **facts, not copy**: the brief holds
what is true about the edition, and copy is either assembled from it or written from it.
See `briefs/robert-longo-le-26.yaml` for the full annotated example.

| Section | Fields | Used for |
|---|---|---|
| `release` | campaign code, mechanic (draw / timed / ranked auction), window, early access date and code, launch date, close date, framing code, fundraiser | internal names, subjects, every deadline sentence, the framing smart-content block |
| `artist` | name, surname, first name, the exact words after "collaboration with", debut / latest / second, partner estate or foundation, quote and attribution | opener frame, recap frame, quote block |
| `edition` | unit (print / sculpture / collectable), count, medium, size, how it is signed, numbered, technique facts | "a trio of new limited edition prints", the production sentence |
| `artworks[]` | title, short title, series, facts, card line | headline, cards, "enter the draw for X, Y and Z" |
| `context` | opener choice, artist facts, subject hook, hook, Early Access note, recap | the bounded slots |
| `post_purchase` | update dates, framed and unframed ship windows, delay phrase | the whole TRNS sequence |

The `facts` lists are what make the constraints enforceable. A bounded sentence may only
contain numbers and proper nouns that appear in the facts. If the writer, human or AI,
wants to say "commissioned by the New York Times in 2002", that has to be in the facts
first. The validator checks it.

## 4. Where AI is allowed, and how it is held

**The contract** (`prompts/slot-contract.md`). The AI never sees a whole email and never
writes one. It fills one named slot: hook (45 words), card line (15 to 30 words), subject
hook (3 to 8 words), Early Access note (60 words), technique sentence (35 words), or a
delay reason (25 words). The prompt carries the facts, eight published examples of that
exact slot pulled from the archive, the banned list inline, twelve rules, and asks for three
candidates and nothing else.

**The validator** (`validate.py`). Mechanical, no AI. Run on every candidate and on the
assembled email. Blocks on: banned words and phrases, em dashes and unspaced dashes,
exclamation marks, questions, American spelling, 12-hour times, ordinal dates, GMT/BST,
"limited-edition" with a hyphen, sentences over 35 words, and any number or capitalised
name that is not in the brief's facts. Warns on: paragraphs over 60 words, "iconic" and
nine other words used more than once per email, and split words. When run on the real
Longo copy it warns that "iconic" appears three times in one email and blocks the Early
Access note for a 39-word sentence, which is the rule doing its job; loosen the cap if you
disagree with it.

**The review.** The output shows the email with bounded slots highlighted and everything
else read-only. The reviewer picks a candidate, edits it, or writes their own. Nothing
leaves without a person choosing it.

**Why this reads as yours and not as generated.** Generated copy gives itself away in the
structure it chooses, the adjectives it reaches for, the padding, and the invented detail.
Here the AI does not choose the structure, the opener, the CTA, the deadline sentence or
the sign-off. It cannot add a fact. It cannot use the 89 words and phrases on the banned list
or the eleven words you overuse. It gets 45 words at most, and it is imitating eight of your
own sentences of the same kind. What survives that is a sentence or two in your register,
which a person then approves. The rules are in `docs/02-voice-and-negatives.md`, each with
the evidence from the archive behind it.

**The recommendation is still to start without AI.** The templating removes most of the
work on its own, and the human-written slots become the example library the AI later
learns the register from.

## 5. The tool

**Prototype:** *Copy Generator* — https://claude.ai/code/artifact/d10df239-0479-479e-baa3-787074c504ae
(private until shared from the page's share menu; source in `tool/copy-generator.html`).

Three screens. **Write** is the announcement email as one document: the writer types three
paragraphs, and the gutter names them opener, hook and making. Everything else in the email is
already filled in from the facts and shown in grey. The opener arrives written, with six wordings
drawn from the archive to choose between. The right-hand panel follows whichever block has the
cursor: what the block is for, the mechanical checks running as you type, and every place that
block lands with the copy either side of it. A button asks Claude to read the block in all of
those places at once and say where it does not sit well, which is the check a writer cannot do by
eye. **Details** is the facts, with a live panel showing the lines they build. **Everything else**
is the whole campaign, 7 posts, 5 tweets and 12 emails, assembled and ready to copy.

The older single-page prototype is still in `tool/index.html`; *Copy Generator* supersedes it.

It is the brief form on the left and the generated sequence on the right. Load the Robert
Longo (draw) or Gregory Crewdson (timed) brief, or start blank. Every sentence in the output
is marked as locked house text, a frame filled from your facts, or a highlighted free-text
slot. The validator runs as you type and blocks an email that breaks a rule. Each free-text
slot has a "Suggest three with Claude" button that sends the slot contract, the facts and
the published examples, and checks each candidate against the rules before you pick one.
"Copy for HubSpot" copies the email as plain text, each part on a labelled line. Edits stay in your
browser; nothing is stored anywhere else. It is a proof of concept: the templates and rules
in it mirror `templates/` and `validate.py`, and would be maintained in one place in a real
build.

What is in this repository:

```
briefs/       one YAML per release: robert-longo-le-26 (draw), gregory-crewdson-tl-26 (timed, 48 hours), grayson-perry-tl-26 (timed, one week)
templates/    ig-set (the Instagram feed set), email-set (the comms plan's emails), trns-printing, and the earlier single-email templates
render.py     brief + template → text, with date, count and phrase filters
validate.py   the mechanical rules
app.py        the page served from a small server: the templates render it, Claude is called with a server-side key, Notion is read and written
bridge.py     the page's state as a brief, and a rendered set split into the plan's items
notion.py     the comms plan in Notion: find the campaign's rows, write each item's Copy
render.yaml   the Render blueprint; requirements.txt, what it installs; gunicorn.conf.py, how the server runs
prompts/      the AI slot contract
docs/         the taxonomy of your emails, the voice rules with evidence, the brief checklist, the comms plan item by item, what the framework covers and what it never will
out/          the three campaigns rendered, so you can compare with what was sent
tool/         release-copy.xlsx, the whole system as one workbook, and build_release_copy.py, which builds it; index.html, the earlier prototype page
```

**The workbook, `tool/release-copy.xlsx`**, is the same system with no code. Inputs holds the
facts and the fragments (blue on yellow), with a card line per work among them. Lines holds every fixed sentence, one row each,
with its placeholders. Posts, Tweets and Emails assemble the outputs by formula. Fill Inputs and
read the three sheets; edit a line once on Lines to change every future release. Set the mechanic
to draw or timed, and the window to 48 hours or one week, and the rows that do not apply say so.
`tool/build_release_copy.py` builds it from a brief, so there is one workbook per release in
`tool/`, and `tool/check_workbook.py` evaluates every formula and checks the workbook against the
templates line by line for every brief (it passes for all six).

**Stress-tested on three more timed releases** built from what was sent: Ai Weiwei's Self-Portrait
Embroidery (four framed embroideries, sold singly, in pairs or as a quartet, one week), the Lucian
Freud Estate's Portraits 1952–2002 (an estate, nothing signed, a partner credit, 48 hours) and Joel
Mesler's I Love You (a debut, one print in four colourways, 48 hours). Four things broke and are
fixed: the medium was hard-coded as "print" in seven lines (now an input, `unit`, written as "a
print" or "an embroidery"); "collaboration with" took the artist's name (now `collab_with`, so an
estate reads correctly while the works stay "by Lucian Freud"); the first-purchase framing offer
was missing (now a code on Inputs, blank for none, which adds the line to Early Access, Now Live,
3 days to go and Last chance); and the validator refused a date range like 1952–2002 as an unspaced
dash. Two things are the writer's call, not the system's: five features make a heavy line on
Instagram, and the announcement tweet carries the whole hook, so it needs X Premium.

**And on three draw releases:** the Salvador Dalí Estate's three titled prints (an estate stamp, an
edition of 400), Glenn Ligon's pair of "Untitled (…)" prints (a debut, an edition of 75) and
Maurizio Cattelan's Window (a single print from an artist we had released sculptures with, so
"debut" would be wrong and the first-print fact goes in the qualifier). The templates handled all
three; the workbook did not, because its Inputs sheet had one title cell, so a pair or a trio lost
every title but the first in the status lines, the headline, the last-chance opener and the cards.
Inputs now has three title cells, the lines join them ("‘The Spectre of Sex Appeal’, ‘Millet's
Architectonic Angelus’ and ‘The Phantom Cart’"), and each title gets its own card with a singular
card line. Outside the plan's list, and so outside the system: the advisor's outreach to
oversubscribed draw entrants, the repeat-buyer survey, and the LE past-collector early access.

`templates/email-set.txt` renders the emails in the comms plan from the same brief as the
Instagram set: Announcement (TL and LE), Welcome, Early Access (TL Flow, TL Artist PP, Insiders
for TL and LE signed by the advisor, LE early/exclusive access), Now Live, Halfway for a 48-hour
window or 5 days to go and 3 days to go for a week, Last chance (TL and LE), the two LE surveys,
and this release's paragraph for the Monthly Preview. The artist's own email is rare and stays
hand-written. That works because the fragments are written voice-neutral: the hook is about the
work with no "we" or "our"; the making line says "printmakers at Make-Ready"
and the template adds "our"; features never say "our". `templates/ig-set.txt` is the whole
Instagram feed set from one skeleton (status line, substance, features line, action line): five
status lines, three CTAs, one deadline form, the same fragments, no menus. The Insiders account posts
the same captions (the archive shows them near-identical), so each post carries a channel tag
instead of new lines: Announcement, Now Live and Halfway for a timed edition, Announcement for a
draw. `templates/twitter-set.txt` is the tweets: the post's status line with the X handle, the
hook on the announcement only, the beneficiary named once, and an action line that ends with the
release's link. No features line, no hashtag, no bio. The workbook and the templates carry the
same lines.

**What Claude is asked for, and how it is held.** The suggestion from the product page is told
to restate, never to lift: every idea in sentences of its own, a different opening from the
page's, a different order, and shorter, the hook two sentences of 25 to 45 words, the making
line under 30, a card line 15 to 25. The page checks the answer for any run of ten words copied
from the page, asks once more with the fault named if it finds one, and marks what remains. The
opener comes back whole, the first sentence of the announcement in one of the three shapes, not
a few words for the end of the framed one. When the artist posts in the first person the hook is
asked for without the artist's name; and when a hook names them anyway, the generate step first
has Claude rewrite it in the first person for the artist's posts and tweets, for approval, before
the tweets are measured. A tweet rewrite must carry its one idea inside the first sentence, as a
clause, never as a participle phrase standing alone, and never with an em dash; an em dash in
anything Claude returns is mended to the house dash before it is shown. The surname the copy
uses after the first mention is a detail, blank for the last word of the name, "Ai" for Ai
Weiwei, and the hashtag is made from the name. The model is `claude-fable-5-1`.

**The opener can be written whole.** The archive's announcements open with a framed sentence 49
times in 58: a lead ("We're delighted to announce our latest collaboration with"), the work and the
edition phrase, a few words from the writer, and what it supports. One in ten opens on the artwork
instead: "Surveillance and defiance bubble to the surface in a new limited edition silkscreen print
by Ai Weiwei." The tool offers both. The lead menu has three more entries, "The artist presents",
"An image first" and "In your own words", and choosing one turns the opener into a single field
holding that shape, blanks marked in square brackets, for the writer to finish. What that does to
the system: the first sentence stops being house copy and becomes a fourth fragment, held to the
same discipline as the hook, checked as it is typed (the artist in full, since this is the first
mention; the words "limited edition"; one sentence; no blank left), proofread by Claude with one
extra question, whether it pre-empts the hook that follows it, and never reused. The four other
emails that carry the work intro, Now Live, the Insiders and Early Access emails and the Monthly
Preview, keep the framed line, so their guarantees hold and the qualifier keeps its job there. A
written opener that leaves out the beneficiary hands that line to the features list. Clearing the
field goes back to the frame. The templates take `context.opener`, the workbook an `opener` cell,
and the page sends the sentence it shows, framed or written, so the server renders the same line.

**The announcement tweet never fits.** The hook is two or three sentences and X allows 280
characters, a link counting as 23, so every announcement tweet in every brief runs over, by 140
to 300 characters. Cutting the hook alone does not work either: the tweet's fixed lines take 200
or more of the 280, so the hook comes out as a fragment. The archive's own announcement tweets
were written as tweets, with a shorter frame and one hook sentence at most. So the tool has a
generate step, the one place it lets Claude write: Everything else stays blank until "Generate
comms plan copy" is pressed; the templates render; any tweet over the limit is written again
whole, as a tweet, beside the original; and each rewrite is approved, edited or replaced before
anything is filled in. What the rewrite must keep is checked rather than locked, and shown under
it as it is edited: the titles, the artist, the words "limited edition", the launch or closing
date, the beneficiary, the link, and the count. Approval waits until all of them hold. Without
Claude the same screen takes the rewrite by hand. Everything else on the screen is assembled, not
written, and needs no approval.

**The artist's own posts**, `templates/artist-set.txt`: the plan holds as many posts on the
artist's channels as on ours, and the archive's are the same six phases in the artist's voice.
Coming soon, announcement, sustain, now live, still time and last chance on the artist's
Instagram, and the tweets to match; stories carry no copy in the plan and are not made. Built to
what the archive's artist posts do: the announcement carries the hook, the sustain and the last
chance carry the making line, and the edition appears in the announcement and the live post as
one sentence, "Each print is signed and numbered, with free worldwide shipping", the form 78
artist posts use, never as the features list, which reads as a shop on an artist's account. No
bio or quote, which would be redundant there. A details field sets the voice: first person ("my
latest collaboration with @avant.arte"), which is 63% of the archive, or third person for a
studio or an estate ("by Grayson Perry, created in collaboration with @avant.arte"). In the first
person a hook that names the artist reads as someone else speaking, and the checks say so. The
workbook does not carry the artist set.

Run it:

```
python3 render.py briefs/grayson-perry-tl-26.yaml all
python3 render.py briefs/robert-longo-le-26.yaml email-set
python3 tool/build_release_copy.py
```

Each rendered file carries the HubSpot internal name in your convention, the subject, the
preview text, and the body with each part on a labelled line (`Kicker:`, `Headline:`, then the
body, `CTA:`, `Card:`, `Quote:`) so it maps onto your HubSpot template
one block at a time.

**Running it on Render.** `app.py` serves the same page from a small Flask server, so it runs
outside claude.ai and can reach Notion. Served that way, the Everything else screen is rendered
by the templates in `templates/` and checked by `validate.py`, exactly as the command line does.
The page's own assembly is then compared against the templates' text item by item, and the band
at the top of the screen says whether they agree and lists any difference; the product pages
count as the release's facts, so a number or a name that is on the page passes the validator.
Claude is called from the server, with a key that never reaches the browser. When Notion is
configured, a panel on the right lists the plan's campaigns to choose from, most recently edited
first, with the one that names this release's artist and title preselected. Choosing one reads
the plan's rows for it, shows which already carry copy, and a button writes each item's text
into its row's Copy field.

**The plan decides what is written.** Inside a campaign, Everything else is the plan itself: the
campaign's rows in Notion, those ticked "Needs copy", in phase order. Each row is given a shape,
the template item it is written from, guessed from its channel and name: "Available Now" on
Twitter is the live tweet, a second "Sustain" on Instagram is the artist's words, "Early Access
(LE Insiders) (Sam)" and "(Curtis)" are the same Insiders email. The shape is a menu on the row,
so an uncertain guess is a click to correct, and "By hand" leaves the row alone. Rows the tool has
no shape for, the stories, the partner's posts, a deep dive, are listed and left alone so the writer
sees them. Rows that already carry copy keep it, unless the tool wrote that copy itself, until the writer swaps it. The
templates take each phase's date from the rows' "Live Date", so "3 days to go" goes out when the
plan says. Generate only rewrites the tweets the plan has, and Write puts each row's copy into
that row, by its id, never by its name. Nothing is written the plan lacks. Outside a campaign the
page falls back to the whole set. Three more property names can be set if the plan's differ:
`NOTION_PROP_NEEDS` ("Needs copy"), `NOTION_PROP_DATE` ("Live Date") and `NOTION_PROP_PHASE`
("Campaign Phase").

**Suggestions come as choices.** "Suggest the email from this page" opens a dialogue rather than
filling the side panel: three openers, three hooks, three making lines and a line per card, each
with where on the page it came from and the checks run on it. Use puts one into the email; "Three
more" asks Claude for three others unlike the ones offered; "Write it myself" goes to that field
in the email. The three openers follow the three house structures: the classic "We're delighted to
announce our latest collaboration with X – ‘Title’, a new limited edition print, …" with a few
words of idea; "In our latest collaboration, X presents ‘Title’, a new limited edition print…",
where a foundation or estate presents when the collaboration is with one; and the image first,
"[Princesses take centre stage] in a pair of new limited edition prints by X.", a subject and a
verb with some flair, which the email opens with that clause selected, ready to be overwritten.
One of each as a rule, with a second image-first version standing in where the classic or the
presents structure sits badly. Two works can both be named; with three or more, none is, and the
edition phrase carries them; an opener that breaks either is flagged. A sibling artwork whose
page is identical to the first still gets a card line, written from its title to sit beside the
first card rather than repeat it. "Made at Make-Ready" in the details decides whether the making
line should say "printmakers at Make-Ready" or must not mention it.

**The broadcast channel**, `templates/broadcast-set.txt`: the announcement, now-live and last-chance
emails as messages, features as sentences rather than bullets ("Signed by the artist. Individually
numbered.") and "link in bio" where the email has a button. In a campaign a row on a broadcast
channel takes one of those three shapes.

**Regenerating is a choice.** A change to the details or the fragments does not take the
generated copy away: the screen still shows it, following the change at once, with the approved
tweets as they were, and a line at the top offers two ways to bring it up to date: generate
again keeping the approved tweets, or generate again and redo them. Writing into Notion waits
for one of them. Keeping them, everything else is written afresh and each approved
tweet stands as it is; one comes back for approval only if a fact it must carry has changed (a
date, a title, the link), and then Claude writes it again close to the approved version, saying
which fact moved. Redoing them, Claude writes every tweet again, close to the approved version,
and each comes back for approval with the approved version a click away. A hook that names the
artist has its first-person version kept while the hook is unchanged and written again when it
has changed, whichever is chosen. Once filled in, the copy Claude wrote carries a "Redo with
Claude" button, on the row in the plan or on the item outside one, for a fresh take with the
approved version a click away; the artist's posts that carry the hook in their voice have one
for the hook. A shape change that brings in a new tweet writes that one and carries the rest. So a change to the email
copy costs no approvals at all, and putting it into the plan is one press.

**Writing touches only what changed.** A row already carrying the copy the tool would write is
left alone, and the Write button counts only the rows whose copy differs. A row whose copy the
tool wrote earlier is replaced when the tool's copy changes; a row whose copy someone wrote or
edited in Notion is kept, shown beside the tool's version, until the writer swaps it. Each row's
line says which it is, with Replace or Keep beside it, and the Notion panel can replace every
kept row at once. The draft remembers what the tool wrote, so this holds for anyone who opens the
campaign; rows written before the tool kept that record look like someone else's copy the first
time round, so they are kept until replaced once.

**A rewritten tweet opens as the tweet did.** The announcement as written begins "Announcing",
and the rewrite must too; the checklist says so, and the count beside the box updates as you
type, turning amber over 280.

**Campaigns and drafts.** Served, the page opens on the plan's campaigns, read from the campaigns
database the plan's Campaign column points to, most recently edited first. Choose one and the
release is worked on inside it; a draft of the whole release, details, page, fragments and the
approved copy, is saved on the campaign's own Notion page four seconds after the last change, in
a text property called "Copy generator", so anyone can pick it up later from any browser. The
button at the top of the page switches campaigns and the line beside it says when the draft was
last saved. Add that property to the campaigns database once, type Text, and hide it from your
views; the page says so if it is missing. A release can also be worked on outside any campaign,
kept in the browser only. Each campaign has its own address, `/c/<id>/<name>`, with the screen
after the `#`, so a refresh or a shared link opens that campaign on that screen rather than
whatever was open last; the root is the list of campaigns, and the browser's back button steps
between them. After a refresh the templates run on the server once more before the rows can be
written, and the Notion panel says so while it waits. Whenever the page is waiting on Notion, the
server or Claude for more than a moment, a holding card sits over the page saying what it is
waiting for: opening a campaign, reading the campaigns or the plan's rows, rendering the
templates, Claude writing, or writing rows into Copy one at a time. It stays up half a second
once shown, so a quick answer never flashes it, and after twelve seconds it adds that it is still
working. Two people in the same campaign overwrite each other: the later save
wins.

**When the server does not answer.** The app answers every call the page makes in JSON, an error
included, so a page of HTML arriving in its place means the host answered for it: the app was
restarting or could not be reached. Where asking again does no harm, which is rendering the
templates and everything read from Notion, the page asks twice more over a few seconds before
saying so, and Try again sits beside the message. The rows are only ever written from the
server's rendering, never from the page's own assembly, so Write waits for it. A draft the server
did not take stays marked as unsaved and is sent again, ten seconds on and then at longer
intervals, and once more on leaving the page or the campaign. A write is sent once only: if its
answer is lost the rows are read again, and the panel says how many were written all the same.

`render.yaml` describes the service, and `gunicorn.conf.py` how it runs: two workers of eight
threads each. Nearly everything a request waits on is somewhere else, Claude for a minute or more
and Notion for about a second a row, and with one request to a worker two of those at once left
nothing to answer Render's health check. Render stops sending an instance its requests once that
check has failed for fifteen seconds, and answers them itself with an error page. On Render,
create a Blueprint from this repository and set the variables it declares:

```
ANTHROPIC_API_KEY    for the two AI buttons; without it they say so and the checks still run
NOTION_TOKEN         an internal integration; connect it to the comms plan database in Notion,
                     and to the campaigns database the plan's Campaign column points to,
                     which needs a Text property called "Copy generator" for the drafts
NOTION_DATABASE_ID   the database's id, the 32 characters in its URL
APP_PASSWORD         optional; if set, the whole app asks for it (any username)
GOOGLE_CLIENT_ID     with GOOGLE_CLIENT_SECRET: sign in with Google instead; see below
ALLOWED_DOMAINS      the Google accounts let in, by domain; default avantarte.com
ALLOWED_EMAILS       optional single addresses from other domains
SECRET_KEY           signs the sign-in cookie; the blueprint has Render generate one
CLAUDE_MODEL         optional, default claude-fable-5-1
```

The plan's property names and types are read from the database rather than assumed. The
defaults are "Campaign text" for the campaign, "Channel Name" for the channel and "Copy" for
the copy; set `NOTION_PROP_CAMPAIGN`, `NOTION_PROP_CHANNEL` or `NOTION_PROP_COPY` if the
database names them differently, and `NOTION_PROP_STATE` if the drafts' property is not called
"Copy generator". Copy has to be a rich text property to be written. Rows are
found by the chosen campaign's id, so the spelling of its name never matters; if the campaigns
database cannot be listed, a typed name is matched by containment instead, and a name that
matches more than one campaign is refused rather than written into both. Nothing can be written
until the generate step has run and every cut is approved. Items are matched to rows by channel
and name, the artist's channels included: an Instagram caption goes to the Main and Insiders rows
where the plan has both, an email that stands for two rows ("Now Live (TL Flow and Non-flow)")
is written to both, and an item with no row is listed rather than written. Nothing is written
until "Write … rows into Copy" is pressed; it overwrites the rows it names and no others, and a
row already carrying the same copy is not named.

**Signing in with Google.** With a Google client set, everyone signs in with a Google account on
an allowed domain, and stays signed in for thirty days; the password is not asked for. To set it
up once: in Google Cloud Console, make a project (or use the workspace's), set the OAuth consent
screen to Internal so only avantarte.com accounts can sign in at all, then create an OAuth client
of type Web application with the authorised redirect URI `https://<your service>.onrender.com/auth/callback`.
Google insists on an exact match for that address, scheme, host and path; the app builds it from
Render's own address for the service, and `PUBLIC_URL` overrides that once the app has a custom
domain.
Put the client id and secret into `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` on Render;
`ALLOWED_DOMAINS` is avantarte.com unless you say otherwise, and `ALLOWED_EMAILS` lets named
addresses from other domains in. Someone signed out mid-session is sent to the sign-in page and
back to the same campaign afterwards. `/logout` signs out; the header has the link.

Locally: `pip install -r requirements.txt`, copy `.env.example` to `.env` and fill in what you
have (nothing is required), then `python3 app.py` and open http://127.0.0.1:8000/v1 (V2 is at `/`). `.env` is
ignored by git.

How it would grow into the tool you described:

1. **Brief entry.** A form (Airtable, Notion, a small web page) that writes the YAML. The
   facts lists are the important fields; the bounded fields are optional at entry.
2. **Templates in this repo.** Plain text with Jinja tags. HubSpot's own HubL is a Jinja
   dialect, so the syntax is familiar and the locked blocks could eventually move into
   HubSpot modules. Every change to locked copy is a diff someone approves.
3. **Renderer and validator**, as here. Menus in `render.py` give controlled variation:
   add an opener to the list, never let the AI invent one.
4. **AI step**, optional, per slot, producing candidates that go through the validator.
5. **Review page** showing bounded slots highlighted. Output copied into HubSpot by module,
   or pushed through the Marketing Email API to create drafts with the right internal name.
6. **Example library.** A script over the archive that extracts, for each slot type, the
   most recent published examples. That is the few-shot material and it refreshes itself.

### V2, the standard version

V2 is one conversation with an agent, and it is what opens at `/`; the page above is kept at `/v1`. The writer gives the details and
the product descriptions, picks one of three email versions and edits it, and answers a short
debrief whose reasons become lessons shared by every writer. The agent then proposes the rest of the
plan, within strict rules enforced in code, and the writer approves every piece one at a time before
anything is written into Notion. What was asked for is in `intent/copy-generator-v2.md`, and how it is
built is in `intent/copy-generator-v2.plan.md`. To run it with no keys, against three real
releases kept in `tests/fixtures/`, start the app with `V2_FAKES=1`.

## 6. Rollout

| Phase | Scope | AI | What it buys |
|---|---|---|---|
| 1 | Post-purchase sequence (printing, signing, framing, dispatch, on track, delays), Last Chance, Now Live, Halfway, Edition Closed, Edition Number Confirmed, surveys, sign-up confirmation | none | These are 0% free text. Dates typed once, formats fixed, no split words, ten minutes per release instead of an afternoon |
| 2 | Announcement and Early Access, both mechanics, with human-written slots; the brief form; the example library | none | The full release runs from one brief. Writers write 170 words, not 1,500 |
| 3 | AI candidates for hook, card line, subject hook; validator; review page. Run alongside human-written for five releases and compare opens and clicks | bounded | Decide with data whether AI slots are worth keeping |
| 4 | Sustain and deep dives | checker only | Editorial stays human; the validator flags rule breaks before send |

## 7. Decisions needed from you

- **Dispatch window format.** The most common current form is `by 23 - 30 October` (103
  uses this year). `between 23 and 30 October` reads better. Pick one; the template
  enforces it.
- **Subject separators.** The pattern emerging is `Artist – …` for marketing and
  `Artist · …` for post-purchase. Confirm and it becomes a rule.
- **Announcement subjects** have two shapes: `Artist – noun phrase` and `Artist verb
  phrase` ("Yoon Hyup transforms memory into rhythm"). The template does the first. Add the
  second as a menu option if you want it.
- **The caps and the banned list.** "Iconic" once per email is the strictest call in the
  rules. The judgement-call words are listed with counts in the voice doc.
- **Advisor emails.** Insiders and outreach emails are the same body with a first-person
  opener and a sign-off. They can go through the tool with a `signed_by_advisor` field, or
  stay hand-written.
- **Who writes the brief**, and whether the facts come from the release page in your
  system rather than being retyped.
- **HubSpot integration**: paste by module first, API later.
