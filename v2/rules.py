"""The rules V2 holds copy to, and what each finding does.

V1's validate.py is used as it is, but on its own it falls short for V2 in three ways: it reports most
findings as warnings; its tweet and caption rules run only under [TWEET] and [CAPTION] markers, which
bridge.split_set removes; and validate.facts leaves out the writer's own words. So severity is set
here, rules run by the piece's kind, and copy may assert what is in the details, the product pages or
the writer's email. The checks that V1 kept only in its page (tool/copy-generator.html, line numbers
in brackets) are ported here too.

A finding is {"rule", "severity", "message"}. "block" stops anything Claude wrote or tweaked from
reaching the writer: it goes back with the finding named (once; a tweet's rewrite, up to three
times), and is not shown if it still fails.
"warn" is shown and never blocks. The writer's own words run through the same rules and nothing
blocks them; approving a piece with a "block" finding in it takes a second press that names it.
"""
import re
from difflib import SequenceMatcher

import validate
from validate import BANNED, CAPPED, HOUSE_PROPER, LOCKED_OK, LOCKED_OK_Q
from validate import x_len as _x_len

from . import details as D
from .provenance import TOKEN

X_LIMIT = 280
BAND = (180, 220)                 # what a rewritten tweet aims for, as X counts it
CEILING = 240                     # what it may never pass, unless its must-haves force it
ROOM = 40                         # what a rewrite keeps, in characters, for the idea from the story
LIFT = 10                         # this many words in a row is a copied sentence, not a restatement (1340)

# the page's own banned list (665); Claude is held to it and to validate.py's
PAGE_BANNED = ["don't miss out", "miss out", "hurry", "act now", "shop now", "last call", "elevate", "delve",
               "dive into", "tapestry of", "testament to", "journey through", "unleash", "embark", "captivating",
               "mesmerising", "breathtaking", "stunning", "must-have", "prestigious", "seamless", "effortless",
               "cutting-edge", "nestled", "boasts", "showcases", "look no further", "not only", "at the heart of",
               "perfect for", "we're thrilled", "thrilled to", "excited to announce", "one-of-a-kind", "product",
               "item", "drop", "raffle", "customer"]
ALL_BANNED = list(dict.fromkeys(BANNED + PAGE_BANNED))
# the page's house names (664), with validate.py's (49)
PROPER = HOUSE_PROPER | set("Avant Arte Make-Ready UK Insiders Instagram X I I'm I'd I've It's".split())
# the most each part of the email may run to, in words (SPEC, 667)
MAX_WORDS = {"opener": 35, "hook": 70, "making": 45, "card": 30, "qualifier": 10}
LINK_IN_BIO = re.compile(r"link in (our |my |the )?bio", re.I)
# the labels an email's lines carry in the templates ("Subject:", "Kicker:", "CTA:")
LABEL = re.compile(r"(?m)^(Subject|Preview|Kicker|Headline|CTA|Card|Quote):[ \t]*")


def x_len(text):
    """A tweet's length as X counts it, with the link's stand-in counted as the link it stands for (23)."""
    return _x_len((text or "").replace(D.LINK, "https://x.co/" + "x" * 12))


def finding(rule, message, severity="block"):
    return {"rule": rule, "severity": severity, "message": message}


def blocking(findings):
    return [f for f in findings if f["severity"] == "block"]


def _dedupe(findings):
    seen, out = set(), []
    for f in findings:
        if f["message"] not in seen:
            seen.add(f["message"])
            out.append(f)
    return out


# ------------------------------------------------------------------ what copy may assert
class Sources:
    """What copy may assert: the details, the product pages and the writer's email. A number or a
    capitalised name in Claude's copy must be in one of them."""

    def __init__(self, facts=None, pages="", email="", brief=None):
        self.facts = D.tidy(facts)
        self.pages = pages or ""
        self.email = email or ""
        nums, words = validate.facts(brief) if brief else (set(), set())
        extra = " ".join([self.pages, self.email] + [str(v) for v in self.facts.values() if isinstance(v, (str, int))])
        nums = set(nums) | {int(x) for x in re.findall(r"\d+", extra)}
        found = set(re.findall(r"[\w'’.-]+", extra))
        found |= {w.strip("'’.-") for w in found}
        found |= {w.removesuffix("'s").removesuffix("’s") for w in found}
        self.nums, self.words = nums, set(words) | found


def style(text):
    """The rules all copy keeps, wherever it goes: validate.check_bounded's, with the page's banned list."""
    out, low = [], (text or "").lower()
    for p in ALL_BANNED:
        if re.search(r"(?<![\w-])" + re.escape(p) + r"(?![\w-])", low):
            out.append(finding("banned", f"“{p}” is on the banned list."))
    errors = []
    validate.dash_and_spelling(text or "", low, errors)
    out += [finding("style", e[:1].upper() + e[1:] + ".") for e in errors]
    if any("!" in line for line in (text or "").splitlines() if not any(ok in line for ok in LOCKED_OK)):
        out.append(finding("exclamation", "An exclamation mark."))
    if any("?" in line for line in (text or "").splitlines() if not any(ok in line for ok in LOCKED_OK_Q)):
        out.append(finding("question", "A question mark: no rhetorical questions."))
    for s in validate.sentences(text or ""):
        n = len(s.split())
        if n > 35:
            out.append(finding("long-sentence", f"A sentence of {n} words; the most is 35: “{s[:48]}…”"))
        if len(re.findall(r"\s[–—-]\s", s)) >= 2:
            out.append(finding("aside", "Two dashes around an aside, which reads as machine-written. Use commas.", "warn"))
    for w, cap in CAPPED.items():
        n = len(re.findall(rf"\b{w}\b", low))
        if n > cap:
            out.append(finding("overused", f"“{w}” {n} times; once is the house's limit.", "warn"))
    return _dedupe(out)


# ------------------------------------------------------------------ the copy toolkit (docs/07-copy-toolkit.md)
# The team's vocabulary and set phrases, held to what the agent writes: a version of the email, a
# rewritten tweet, the story in the artist's voice. They are not run on a whole piece, because the
# templates' own lines (V1's copy) still say some of what the toolkit rules out. (say this, not that, why)
TOOLKIT = [
    (r"limited print edition", "limited edition print"), (r"silkscreen print edition", "limited edition silkscreen print"),
    (r"limited sculpture edition", "limited edition sculpture"), (r"limited artwork edition", "limited edition artwork"),
    (r"edition of (?:prints|sculptures|artworks)", "edition"), (r"(?:print|sculpture|artwork) editions?", "edition, or print, sculpture, artwork"),
    (r"collaboration by", "collaboration with"), (r"releasing", "launching"),
    (r"timed release|timed edition|time-limited release", "time-limited edition"),
    (r"screen[ -]?print(?:s|ed|ing)?", "silkscreen print"), (r"hand[ -]signed", "signed"),
    (r"purchas(?:e|es|ed|ing)", "buy, order or collect"), (r"buy now", "“Buy a print”, or the action for this release"),
    (r"sign up for updates", "“Get updates”"),
]
TOOLKIT_NOTES = [
    (r"(?<![A-Z])\bmatt\b", "“matt”: the toolkit spells it “matte”."),
    (r"\b(?:the|this|our|a|new|latest|upcoming|next) release\b", "“release”: the toolkit calls it a collaboration, or the edition."),
    (r"\beach edition\b|\b(?:the|these|both|two|three) editions\b", "“editions”: there is one edition, made up of prints, sculptures or artworks."),
    (r"\b\d{2,} (?:prints|sculptures|artworks|editions)\b", "A count of prints: the toolkit says “edition of 50”, not “50 prints”."),
    (r"(?<![\d:.,/×x-])\b(?:[2-9]|10)\b(?![\d:.,/%-]| ?(?:x|×|cm|mm|gsm|January|February|March|April|May|June|July|August|September|October|November|December)\b)",
     "A number up to ten written as a figure: the toolkit writes it as a word."),
]


def toolkit(text, facts=None):
    """What the copy toolkit rules out in what the agent wrote: a word or set phrase it has a better one
    for blocks, and what may be a matter of context (a “release”, “editions”, a small number in figures)
    is noted. A phrase the details themselves give (a title, the edition phrase the writer typed) is
    the writer's to keep, and is never held against the agent."""
    t, out = text or "", []
    given = " ".join(str(v) for v in D.tidy(facts).values() if isinstance(v, str)).lower() if facts else ""
    spans = []                                    # "limited print edition" is one fault, not that and "print edition"
    for pattern, say in TOOLKIT:
        m = re.search(r"(?<![\w-])(?:" + pattern + r")(?![\w-])", t, re.I)
        if m and m[0].lower() not in given and not any(a < m.end() and m.start() < b for a, b in spans):
            spans.append(m.span())
            out.append(finding("toolkit", f"“{m[0]}”: the copy toolkit says {say}."))
    for pattern, note in TOOLKIT_NOTES:
        m = re.search(pattern, t)
        if m and m[0].lower() not in given:
            out.append(finding("toolkit-note", note, "warn"))
    return out


def sourced(text, sources):
    """Every number and every capitalised name after a sentence's first word must be in the details,
    a product page or the writer's email (check_bounded, and the page's check against the page, 744)."""
    out = []
    text = LABEL.sub("", text or "")              # "Kicker: Launching…": the word after a label starts a line
    for num in sorted({int(x) for x in re.findall(r"\d+", text)}):
        if num not in sources.nums:
            out.append(finding("number", f"The number {num} is in none of the details, the product pages or your email."))
    for s in validate.sentences(text):
        for tok in s.split()[1:]:
            t = tok.strip("“”‘’\"'(),.;:").removesuffix("'s").removesuffix("’s")
            if len(t) > 1 and re.match(r"^[A-Z][\w'’.-]*$", t) and t not in PROPER and t not in sources.words:
                out.append(finding("name", f"“{t}” is in none of the details, the product pages or your email."))
    return _dedupe(out)


def _words(s):
    return re.sub(r"[^\w\s'’]", " ", (s or "").lower()).split()


def lifted(text, pages):
    """The longest run of words copied from a product page (lifted, 1332)."""
    a, b = _words(text), _words(pages)
    if not a or not b:
        return 0
    return SequenceMatcher(None, a, b, autojunk=False).find_longest_match(0, len(a), 0, len(b)).size


def lift(text, sources):
    n = lifted(text, sources.pages)
    return [finding("lifted", f"{n} words in a row are copied from a product page; say it in your own words.")] if n >= LIFT else []


# ------------------------------------------------------------------ by the kind of piece
def kind_of(channel):
    """What a plan row's channel holds: 'tweet', 'caption', 'email', or '' for the rest."""
    c = (channel or "").lower()
    if "twitter" in c:
        return "tweet"
    if "email" in c:
        return "email"
    if "ig" in c and "post" in c:
        return "caption"
    return ""


def kind_rules(text, kind):
    """The rules validate.check_email keeps for its [TWEET] and [CAPTION] markers, by the piece's kind."""
    out = []
    if kind == "tweet":
        if LINK_IN_BIO.search(text or ""):
            out.append(finding("tweet-bio", "A tweet says “link in bio”; a tweet carries the link."))
        n = x_len(text or "")
        if n > X_LIMIT:
            out.append(finding("tweet-length", f"{n} characters as X counts them; X's limit is {X_LIMIT}."))
    if kind == "caption":
        if not LINK_IN_BIO.search(text or ""):
            out.append(finding("caption-bio", "An Instagram caption without “link in bio”."))
        if re.search(r"https?://", text or ""):
            out.append(finding("caption-url", "An Instagram caption with a URL; links go in the bio."))
        if len(text or "") > 650:
            out.append(finding("caption-length", f"A caption of {len(text)} characters (the house's median is 413).", "warn"))
    return out


def check_piece(text, kind, sources):
    """Every rule for one piece of copy as it will go out."""
    return _dedupe(style(text) + sourced(text, sources) + lift(text, sources) + kind_rules(text, kind))


def introduced(before, after, kind, sources):
    """The blocking findings `after` has that `before` didn't: a tweak may never make a piece worse."""
    had = {f["message"] for f in check_piece(before, kind, sources)}
    return [f for f in blocking(check_piece(after, kind, sources)) if f["message"] not in had]


# ------------------------------------------------------------------ the writer's email, part by part
def check_email_part(key, text, facts, blocks, sources, framed_opener=""):
    """The rules for one part of the announcement email: the opener, the story (hook), the production
    line (making), the qualifier, or a card line (checks(), 688). Used on Claude's versions, where a
    block stops a version, and on the writer's own email, where nothing blocks."""
    f, d = D.tidy(facts), D.derived(facts, blocks)
    t = (text or "").strip()
    low, words = t.lower(), len(t.split())
    base = "card" if key.startswith("card_") else key
    out = []
    if not t:
        if key == "qualifier":
            return []
        return [finding("empty", "Nothing written yet.")]
    out += style(t) + sourced(t, sources) + lift(t, sources) + toolkit(t, facts)
    if key != "opener" and re.search(r"\b(we|our|we're|we’re)\b", low):
        out.append(finding("we", "“we” or “our”: the lines around this already say who is speaking."))
    artist = f["artist"].strip()
    if key == "opener":
        if artist and artist not in t:
            out.append(finding("opener-name", f"The opener doesn't give {artist}'s full name."))
        if "limited edition" not in low:
            out.append(finding("opener-edition", "The opener doesn't say it is a limited edition."))
        titles = d["card_titles"]
        if len(titles) > 1 and not d["series"]:
            quoted = "‘" in t
            named = sum(1 for x in titles if (f"‘{x.lower()}’" if quoted else x.lower()) in low)
            if len(titles) == 2 and named == 1:
                out.append(finding("opener-works", "The opener names one of the two works. Name both, or neither."))
            if len(titles) >= 3 and named:
                out.append(finding("opener-works", f"The opener names {named} of the {len(titles)} works. With more than two, name none: the edition phrase carries them."))
        if not t.endswith("."):
            out.append(finding("opener-stop", "The opener ends without a full stop."))
        if len(re.split(r"(?<=[.!?])\s+", t)) > 1:
            out.append(finding("opener-sentence", "The opener is more than one sentence."))
        if re.search(r"\[[^\]]*\]", t):
            out.append(finding("opener-brackets", "Square brackets still to fill in."))
    elif len(artist.split()) > 1 and artist in t:
        out.append(finding("full-name", f"“{artist}” in full; the frame has already named them, so the surname here.", "warn"))
    if key == "qualifier":
        if words > MAX_WORDS["qualifier"]:
            out.append(finding("length", f"{words} words; ten at most."))
        if re.search(r"[.!?]$", t):
            out.append(finding("qualifier-stop", "No full stop here: the line goes on."))
        if artist and artist.lower() in low:
            out.append(finding("qualifier-artist", "The artist is already named in the line."))
        if f["beneficiary"] and f["beneficiary"].lower() in low:
            out.append(finding("qualifier-beneficiary", "The line adds “released in support of” by itself."))
        n = len((framed_opener or "").split())
        if f["beneficiary"] and not d["hook_names_ben"]:
            out.append(finding("qualifier-taken", f"Two clauses after the dash: these words, then “released in support of {f['beneficiary']}”.", "warn"))
        elif n > 28:
            out.append(finding("opener-long", f"{n} words with these in; house openers run 22 to 27.", "warn"))
    elif words > MAX_WORDS[base]:
        out.append(finding("length", f"{words} words; aim for under {MAX_WORDS[base]}."))
    if key == "making":
        if f["made_at_mr"] == "no" and "Make-Ready" in t:
            out.append(finding("make-ready", "Mentions Make-Ready, but the details say it was made elsewhere."))
        if f["made_at_mr"] != "no" and "printmakers at Make-Ready" not in t:
            out.append(finding("make-ready", "Write “printmakers at Make-Ready”; the emails add “our”."))
    if base == "card":
        if len(d["card_titles"]) > 1 and "limited edition" in low:
            out.append(finding("card-edition", "“limited edition” under each of several cards reads as filler."))
        if any(k != key and ((blocks or {}).get(k) or "").strip().lower() == low for k in d["card_keys"]):
            out.append(finding("card-same", "The same line as another card."))
    return _dedupe(out)


# ------------------------------------------------------------------ tweets written again
def tweet_lead(orig):
    """The tweet's first words, which a rewrite keeps (tweetLead, 1699): up to three, before any quote."""
    first = (orig or "").split("\n")[0]
    before = re.split(r"[‘“]", first)[0].strip()
    if not before or not before[0].isupper():
        return ""
    words = re.sub(r"[,:–-]+$", "", before).strip().split()
    return " ".join(words) if len(words) <= 3 else words[0]


_PARTICIPLE_OK = re.compile(r"^(Announcing|Introducing|Presenting|Something|Nothing|Everything|Anything|Morning|Evening|Spring|King|Ring|Bring|Sing|Sting|Wing|Swing|Thing)\b")


def tweet_checklist(text, facts, blocks, orig, artist_tweet=False):
    """What a rewritten tweet must still say (tweetFacts, 1706): [{need, ok, text}]."""
    f, d = D.tidy(facts), D.derived(facts, blocks)
    t = (text or "").strip()
    low = t.lower()

    def has(s):
        return bool(s) and str(s).lower() in low

    def item(need, ok, label):
        return {"need": need, "ok": bool(ok), "text": label}

    out = []
    lead = tweet_lead(orig)
    if lead:
        out.append(item(True, t.startswith(lead), f"Begins “{lead}”"))
    for x in ([f["series_name"]] if d["series"] else d["card_titles"]):
        out.append(item(True, has(x), f"Names ‘{x}’"))
    if artist_tweet and not f["artist_voice"].startswith("third"):
        out.append(item(False, re.search(r"\b(my|I)\b", t), "In the artist's first person"))
    else:
        out.append(item(True, has(f["artist"]), f"Names {f['artist']}"))
    out.append(item(True, "limited edition" in low, "Says limited edition"))
    date = d["close_date"] if d["draw"] else d["launch_date"]
    time = (d["close_time"] if d["draw"] else d["launch_time"]).replace(" UK time", "")
    out.append(item(True, has(date), f"Gives the {'closing' if d['draw'] else 'launch'} date, {date}"))
    out.append(item(tweet_needs_time(facts, blocks, orig, artist_tweet), has(time), f"Gives the time, {time} UK time"))
    if f["beneficiary"]:
        out.append(item(True, has(f["beneficiary"]), f"Names {f['beneficiary']}"))
    out.append(item(True, has(f["link"]), "Has the link"))
    out.append(item(True, "—" not in t, "No em dash"))
    sents = [s.strip() for line in re.split(r"\n+", t) for s in re.split(r"(?<=[.!?])\s+", line)]
    frag = next((s for s in sents if re.match(r"^[A-Z][a-z]+ing\b", s) and not _PARTICIPLE_OK.match(s)), None)
    out.append(item(True, not frag, f"A sentence that is only a participle phrase: “{frag[:40]}…”. Fold it into the first sentence" if frag else "No participle-only sentence"))
    n = x_len(t)
    out.append(item(True, n <= X_LIMIT, f"{n} of {X_LIMIT} characters"))
    return out


def tweet_edition(facts):
    """The edition as a rewritten tweet must give it: the release's own line where that says
    “limited edition”, which the checklist needs, and otherwise the plain form. A line that doesn't
    say it (Robert Longo's “from his acclaimed 'Men in the Cities' series”, which also repeats his
    title) is offered to the rewrite to use only if it fits, never asked for on top."""
    f = D.tidy(facts)
    phrase = f["edition_phrase"] or ""
    return phrase if "limited edition" in phrase.lower() else f"a new limited edition {f['unit']}"


def _must_haves_length(facts, blocks, orig, artist_tweet=False):
    """What the checklist needs of every tweet, without the time, as X counts it: the lead, the titles,
    the edition, the artist, any beneficiary, the date and the link, joined as plainly as a sentence
    allows."""
    f, d = D.tidy(facts), D.derived(facts, blocks)
    mine = artist_tweet and not f["artist_voice"].startswith("third")
    date = d["close_date"] if d["draw"] else d["launch_date"]
    parts = [tweet_lead(orig) or "Announcing", d["work"] + ",", tweet_edition(facts),
             "with Avant Arte" if mine else f"by {f['artist']}",
             f"in support of {f['beneficiary']}." if f["beneficiary"] else "",
             ("Closes " if d["draw"] else "Launches ") + date + ":", f["link"] or "https://x.co/" + "x" * 12]
    return x_len(" ".join(p for p in parts if p))


def tweet_time(facts, blocks):
    """The launch or closing time as a tweet gives it (“14:00 UK time”), or "" if the release has none."""
    d = D.derived(facts, blocks)
    return (d["close_time"] if d["draw"] else d["launch_time"]) or ""


def tweet_needs_time(facts, blocks, orig, artist_tweet=False):
    """Whether a rewritten tweet must give the time: wherever the must-haves, the time and ROOM
    characters for the idea still come in under the ceiling. A tweet more crowded than that (Robert
    Longo's long title and beneficiary, Dalí's three titles) may leave the time out, and is offered
    it to use only if it fits. Asked of every tweet, the time left Longo's no way under 240; asked of
    none, two tweets in three dropped it though they had the room (measured on 1 December)."""
    when = tweet_time(facts, blocks)
    return bool(when) and _must_haves_length(facts, blocks, orig, artist_tweet) + x_len(f" at {when}") + ROOM <= CEILING


def tweet_floor(facts, blocks, orig, artist_tweet=False):
    """The shortest tweet that still says what the checklist needs of it, as X counts it: the
    must-haves, and the time where this tweet must give it. These are all a rewrite is asked for
    (agent.tweet_brief), so the floor counts what the brief requires; the idea from the story comes
    on top of this."""
    floor = _must_haves_length(facts, blocks, orig, artist_tweet)
    if tweet_needs_time(facts, blocks, orig, artist_tweet):
        floor += x_len(f" at {tweet_time(facts, blocks)}")
    return floor


def tweet_target(floor):
    """The band a rewrite aims for and the ceiling it may not pass, as (low, high, ceiling). 180 to
    220 with 240 the ceiling, where the must-haves leave forty characters for the idea; otherwise
    the band moves up from the floor, and only a floor that leaves no room under 240 lifts the
    ceiling, never past X's 280."""
    room = ROOM
    if floor + room <= BAND[1]:
        return BAND[0], BAND[1], CEILING
    if floor + room <= CEILING:
        return floor + 20, CEILING, CEILING
    high = min(floor + 60, X_LIMIT)
    return min(floor + 20, high), high, high


def check_rewrite(text, facts, blocks, orig, sources, artist_tweet=False):
    """A tweet Claude wrote again: the checklist, the rules, and the ceiling (the band is a target,
    measured and shown, not a rule)."""
    out = [finding("tweet-checklist", c["text"] if not c["text"][0].isdigit() else f"Over X's limit: {c['text']}.")
           for c in tweet_checklist(text, facts, blocks, orig, artist_tweet) if c["need"] and not c["ok"]]
    out += check_piece(text, "tweet", sources) + toolkit(text, facts)
    floor = tweet_floor(facts, blocks, orig, artist_tweet)
    _, _, ceiling = tweet_target(floor)
    n = x_len(text or "")
    if X_LIMIT >= n > ceiling:
        out.append(finding("tweet-ceiling", f"{n} characters as X counts them; a rewrite stays under {ceiling}."))
    return _dedupe(out)


def check_voiced(text, orig, facts):
    """The story rewritten in the artist's first person (voiceFacts, 1707)."""
    f, t = D.tidy(facts), (text or "").strip()
    out = []
    if not t:
        out.append(finding("empty", "Nothing written."))
    if D.names_artist(t, f) or (f["artist"] and f["artist"] in t):
        out.append(finding("voice-names", f"It still names {D.derived(f)['surname']}."))
    if not re.search(r"\b(I|my|me|I'm|I’m)\b", t):
        out.append(finding("voice-first", "It doesn't speak in the first person.", "warn"))
    if len(t.split()) > len((orig or "").split()) + 8:
        out.append(finding("voice-longer", "It runs longer than the story it came from.", "warn"))
    return out


# ------------------------------------------------------------------ the three tweaks
FIRST_PERSON = {"i", "me", "my", "mine", "myself"}
PRONOUN_SWAP = {"he": {"i"}, "she": {"i"}, "they": {"i"}, "him": {"me"}, "her": {"my", "me"}, "them": {"me"},
                "his": {"my", "mine"}, "their": {"my"}, "hers": {"mine"}, "theirs": {"mine"}, "himself": {"myself"},
                "herself": {"myself"}, "themselves": {"myself"}, "themself": {"myself"}}
AGREE = {("is", "am"), ("has", "have"), ("does", "do"), ("was", "was"), ("isn't", "am not"), ("he's", "i'm"),
         ("she's", "i'm"), ("they're", "i'm"), ("are", "am"), ("were", "was")}
POINTING = {"here", "this", "it", "these", "they"}
STOPWORDS = set("a an the and or of in on at to for by with from as is was it its this that these those".split())


def _toks(text):
    return [m.group() for m in TOKEN.finditer(text or "")]


def _ops(before, after):
    a, b = _toks(before), _toks(after)
    return a, b, [op for op in SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if op[0] != "equal"]


def _starts_sentence(text, i):
    """Whether token i of text begins a sentence: the first token, or after . ! ? or a line break."""
    spans = [(m.start(), m.end(), m.group()) for m in TOKEN.finditer(text or "")]
    if i == 0:
        return True
    prev_end, prev = spans[i - 1][1], spans[i - 1][2]
    return prev in (".", "!", "?") or "\n" in text[prev_end:spans[i][0]]


def _word_set(text):
    return {w.lower() for w in _toks(text) if w[0].isalnum()}


def _agrees(old, new):
    o, n = old.lower(), new.lower()
    if (o, n) in AGREE:
        return True
    if o.endswith("ies") and n == o[:-3] + "y":
        return True
    if o.endswith("es") and n == o[:-2] and o[-3:-2] in ("s", "x", "z", "h", "o"):
        return True
    return o.endswith("s") and not o.endswith("ss") and n == o[:-1]


def _artist_names(facts):
    """The ways copy names the artist, as token lists, longest first: the full name, the surname,
    "the artist", each also with 's."""
    f, d = D.tidy(facts), D.derived(facts)
    names = []
    for n in {f["artist"], d["surname"], "the artist"}:
        t = [x.lower() for x in _toks(n)]
        if t:
            names += [t, t[:-1] + [t[-1] + "'s"], t[:-1] + [t[-1] + "’s"]]
    return sorted(names, key=len, reverse=True)


def _voice_op_ok(old, new, names):
    """One changed stretch of a voice tweak: names and pronouns swapped for the first person, and a
    verb after one of them made to agree, and nothing else."""
    i = j = 0
    while i < len(old) or j < len(new):
        if i < len(old) and j < len(new):
            hit = next((n for n in names if [x.lower() for x in old[i:i + len(n)]] == n), None)
            if hit and new[j].lower() in FIRST_PERSON:
                i, j = i + len(hit), j + 1
                continue
            o, w = old[i].lower(), new[j].lower()
            if o == w or w in PRONOUN_SWAP.get(o, ()) or _agrees(o, w):
                i, j = i + 1, j + 1
                continue
            if j + 1 < len(new) and (o, f"{w} {new[j + 1].lower()}") in AGREE:
                i, j = i + 1, j + 2
                continue
        return False
    return True


def _in_writer(segments_before, before, a_tokens, i1, i2):
    """Whether tokens i1..i2 of `before` all lie in the writer's words, by the piece's provenance."""
    if i1 == i2:
        return True
    spans, pos = [], 0
    for s in segments_before:
        spans.append((pos, pos + len(s["text"]), s["src"]))
        pos += len(s["text"])
    offsets = [m.start() for m in TOKEN.finditer(before)]
    for k in range(i1, i2):
        at = offsets[k]
        src = next((src for s, e, src in spans if s <= at < e), "house")
        if not src.startswith("writer"):
            return False
    return True


def check_tweak(kind, before, after, segments_before, facts, sources, piece_kind=""):
    """Whether a tweak keeps within its limits on the Rules board, as findings (empty when it does).

    voice: "the artist", the surname, his, her or their to I, me or my, with the verb agreeing, in the
        writer's words, and nothing else.
    repetition: the second mention of the same thing dropped, at most one clause, or a repeated title
        swapped for "it"; never the first mention.
    sense: a pointing word at the start of a sentence in the writer's words ("Here", "This", "It")
        swapped for what it points to, four words at most, all from the details or the writer's email.
    And whatever the kind, the piece may not gain a blocking finding."""
    a, b, ops = _ops(before, after)
    bad = []
    if not ops:
        return [finding("tweak-empty", "The tweak changes nothing.")]
    if kind == "voice":
        names = _artist_names(facts)
        for _, i1, i2, j1, j2 in ops:
            if not _voice_op_ok(a[i1:i2], b[j1:j2], names):
                bad.append(f"changes “{' '.join(a[i1:i2])}” to “{' '.join(b[j1:j2])}”, which is more than the first person")
            elif not _in_writer(segments_before, before, a, i1, i2):
                bad.append(f"changes “{' '.join(a[i1:i2])}”, which is not your words")
    elif kind == "repetition":
        if len(ops) != 1:
            bad.append("changes more than one place")
        else:
            tag, i1, i2, j1, j2 = ops[0]
            earlier = {w.lower() for w in a[:i1]}
            earlier_text = before[:[m.start() for m in TOKEN.finditer(before)][i1]].lower()
            titles = [x.lower() for x in D.derived(facts)["card_titles"]]
            gone = "".join(x if x in ",.'’" else " " + x for x in a[i1:i2]).strip().strip("‘’").strip().lower()
            if tag == "delete":
                words = [w for w in a[i1:i2] if w[0].isalnum()]
                content = [w.lower() for w in words if w.lower() not in STOPWORDS]
                if len(words) > 15 or any(x in (".", "!", "?") for x in a[i1:i2 - 1]):
                    bad.append("drops more than one clause")
                elif not content or any(w not in earlier for w in content):
                    bad.append("drops words that were not said earlier in the piece")
            elif tag == "replace" and [x.lower() for x in b[j1:j2]] == ["it"] and gone in titles and gone in earlier_text:
                pass
            else:
                bad.append("does more than drop a second mention or put “it” for a repeated title")
    elif kind == "sense":
        if len(ops) != 1 or ops[0][0] != "replace":
            bad.append("changes more than one pointing word")
        else:
            _, i1, i2, j1, j2 = ops[0]
            allowed = _word_set(" ".join(str(v) for v in D.tidy(facts).values() if isinstance(v, str)) + " " + sources.email)
            if i2 - i1 != 1 or a[i1].lower() not in POINTING or not _starts_sentence(before, i1):
                bad.append("does more than replace a pointing word at the start of a sentence")
            elif not 1 <= len([w for w in b[j1:j2] if w[0].isalnum()]) <= 4 or any(w.lower() not in allowed for w in b[j1:j2] if w[0].isalnum()):
                bad.append("puts in words that are not in the details or your email, or more than four")
            elif not _in_writer(segments_before, before, a, i1, i2):
                bad.append("changes a word that is not yours")
    else:
        bad.append(f"is a kind of tweak the rules don't allow ({kind})")
    out = [finding("tweak-limits", f"The {kind} tweak {why}.") for why in bad]
    return out + introduced(before, after, piece_kind, sources)
