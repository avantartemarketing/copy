// What the agent has learned, which every writer shares, and the rules it works within.
import { useEffect, useState } from "preact/hooks";
import * as api from "./api.js";
import { html } from "./util.js";

const REACH = { release: "This release", artist: "This artist", every: "Every release" };

export function Learned() {
  const [list, setList] = useState(null), [error, setError] = useState(null), [only, setOnly] = useState("all");
  const [text, setText] = useState(""), [reach, setReach] = useState("every"), [editing, setEditing] = useState({});
  const load = () => api.get("/api/v2/lessons").then(b => setList(b.lessons)).catch(e => setError(e.message));
  useEffect(() => { load(); }, []);
  const save = (body) => api.post("/api/v2/lessons", body).then(load).catch(e => setError(e.message));
  const shown = (list || []).filter(x => only === "all" || (only === "placing") === (x.kind === "placing"));
  const count = (k) => (list || []).filter(x => (k === "placing") === (x.kind === "placing")).length;
  return html`<main class="page chat"><div class="phead"><span class="name">What it has learned</span><span class="work">one set, shared by every writer</span><span class="sp"></span></div>
    <div class="thread">
      <p class="small">Each lesson came from a reason a writer gave for an edit, or was added by hand. A lesson reaches the agent as a note; the rules still run, whatever it says. Anyone can switch one off or reword it, and who did is recorded.</p>
      ${error ? html`<p class="err">${error}</p>` : null}
      <div class="ixf">${[["all", "All"], ["writing", "Writing", count("writing")], ["placing", "Placing rows", count("placing")]].map(([k, l, c]) =>
        html`<button class=${"pillb" + (only === k ? " on" : "")} aria-pressed=${only === k} onClick=${() => setOnly(k)}>${l}${c !== undefined ? html` <span style="color:#6b6b6f">${c}</span>` : null}</button>`)}</div>
      <section class="wcard"><div class="wh">Lessons<span class="n">${list ? `${list.filter(x => x.in_use).length} in use` : "reading…"}</span></div>
        <div class="wb">${shown.map(x => html`<div class=${"lesson" + (x.in_use ? "" : " off")}>
          ${editing[x.id] !== undefined ? html`<input class="ed" value=${editing[x.id]} onInput=${e => setEditing({ ...editing, [x.id]: e.target.value })} />`
            : html`<span class="lt">${x.text}</span>`}
          <span class="small">${REACH[x.reach] || x.reach}${x.artist && x.reach === "artist" ? `: ${x.artist}` : ""}${x.kind === "placing" ? " · placing rows" : ""}. ${x.source || ""}${x.used ? ` Used ${x.used} time${x.used === 1 ? "" : "s"}.` : ""}</span>
          <div style="display:flex;gap:8px">${editing[x.id] !== undefined
            ? html`<button class="sbtn" onClick=${() => save({ id: x.id, text: editing[x.id] }).then(() => { const e = { ...editing }; delete e[x.id]; setEditing(e); })}>Keep the new wording</button>`
            : html`<button class="sbtn quiet" onClick=${() => setEditing({ ...editing, [x.id]: x.text })}>Reword</button>`}
            <button class="sbtn quiet" onClick=${() => save({ id: x.id, in_use: !x.in_use })}>${x.in_use ? "Switch off" : "Switch on"}</button></div></div>`)}
          ${list && !shown.length ? html`<p class="small">Nothing learned yet. Lessons come from the debrief after each email.</p>` : null}</div></section>
      <section class="wcard"><div class="wh">Add a lesson by hand</div><div class="wb">
        <input class="ed" placeholder="One plain sentence the agent can follow" value=${text} onInput=${e => setText(e.target.value)} />
        <div style="display:flex;gap:8px;align-items:center"><span class="seg">${Object.entries(REACH).filter(([k]) => k !== "release").map(([k, l]) =>
          html`<button class=${reach === k ? "on" : ""} onClick=${() => setReach(k)}>${l}</button>`)}</span><span class="sp"></span>
          <button class="act" disabled=${!text.trim()} onClick=${() => save({ text, reach }).then(() => setText(""))}>Add it</button></div></div></section>
    </div></main>`;
}

const MAY = [["Suggest the announcement email.", "A few versions, written from the product descriptions and the details, in three parts: opener, story, production."],
  ["Place a row.", "Say which piece of the plan a row is, from the fixed list of shapes, or leave it to you."],
  ["Tweak your words, and rewrite a tweet.", "Your words in three ways only: voice, repetition, sense. A tweet the template makes too long for X is written again whole, as a tweet."],
  ["Ask.", "About a row it cannot place, or an edit of yours it cannot explain."],
  ["Propose a lesson.", "From an edit of yours and the reason you gave, for you to keep, reword or drop."]];
const NEVER = [["Write a new sentence into the plan.", "Every line there is a house line, your words, your words tweaked, or a tweet it has written again for you to approve."],
  ["Add a fact.", "No date, number, name, place or claim that is not in the details, on a product page or in your email."],
  ["Reword what is locked.", "House lines, dates, times, titles, names, handles, links, codes and features keep their wording. The most it may do to one is drop a second mention."],
  ["Rewrite anything but a tweet.", "A tweak changes a few words. Where more is needed, it asks you."],
  ["Write into Notion.", "Only you do, with the button, and only the rows the button names."],
  ["Overwrite a person.", "A row carrying copy someone wrote keeps it until you say Replace."],
  ["Reach beyond this campaign.", "It sees this release's details, pages, email and rows, the lessons and these rules. Nothing else."],
  ["Loosen a rule.", "No lesson can, nor anything written in a product page or typed into a reason."]];
const TWEAKS = [["Voice", "voice", "The artist's own channels, when the details say their posts are in the first person", "“The artist”, the surname, “his”, “her” or “their”, to “I”, “me” or “my”, with the verb to agree", "Those words and nothing else"],
  ["Rewrite", "length", "A tweet the template makes too long for X", "The whole tweet, written again as a tweet from the details and your words", "Aim for 180 to 220 as X counts it, and never over 240; where the title, the date and the link leave no room, the aim moves up from them, never past X's 280. It begins as the template's tweet did and keeps the title, the artist, “limited edition”, the date, the beneficiary and the link, and the time wherever the tweet has room for it. A draft that runs long or leaves one of those out goes back with its count and what was missing, up to three times."],
  ["Repetition", "rep", "Anywhere within one row", "The second mention of the same thing dropped, or a repeated title swapped for “it”", "One clause at most, and never the first mention"],
  ["Sense", "sense", "Where your paragraph lands without the line it leaned on", "A pointing word (“This”, “It”, “These”) swapped for what it points to", "Four words at most, all from the details or your email"]];
const CHECKED = ["The banned list: 89 words and phrases.", "Eleven overused words, once each in an email.", "The house dash: a spaced en dash, one to a sentence.",
  "British spelling.", "No exclamation marks and no rhetorical questions.", "No sentence over 35 words.", "Times as 14:00 UK time, dates as 30 April.",
  "The copy toolkit's vocabulary, in what the agent writes: limited edition print, silkscreen print, signed, matte, launching, time-limited edition, collaboration with, buy, order or collect.",
  "Every number and name is in the details, on a product page or in your email.", "No ten words in a row lifted from a product page.",
  "A tweet: 280 at most, with its link, its title and its date.", "An Instagram caption: “link in bio”, and no URL.", "“Limited edition”, never hyphenated."];
const PERSON = [["Approve each piece of comms, one at a time.", "There is no way to approve several at once, and no piece goes into Notion until a person has approved it."],
  ["Edit anything in the plan for this release, a house line included.", "The edit is recorded, and the agent may ask why. An edit that breaks a rule above is approved with a second press that names the rule."],
  ["Change a template or a rule for every release.", "That is a change to the tool, made and reviewed by a person."]];

const Rl = ([b, t], kind) => html`<div class=${"rl " + kind}><span class="i"></span><span><b>${b}</b> ${t}</span></div>`;

export function Rules() {
  return html`<main class="page chat"><div class="phead"><span class="name">Rules</span><span class="work">the agent can read this page and cannot change it</span><span class="sp"></span></div>
    <div class="thread">
      <p class="small">What the agent may do, what it may never do, and what the system checks whatever the agent says. A rule changes only when a person changes the tool.</p>
      <section class="card"><div class="ch">What it may do<span class="n">${MAY.length} things</span></div>${MAY.map(x => Rl(x, "sys"))}</section>
      <section class="card"><div class="ch">What it may never do<span class="n">${NEVER.length} things</span></div>${NEVER.map(x => Rl(x, "never"))}</section>
      <section class="card"><div class="ch">What it may change, and the limit on each</div><table class="tbl"><thead><tr><th>Tweak</th><th>Only where</th><th>What may change</th><th>The limit</th></tr></thead>
        <tbody>${TWEAKS.map(([n, k, w, c, l]) => html`<tr><td><span class=${"kind " + k}>${n}</span></td><td>${w}</td><td>${c}</td><td>${l}</td></tr>`)}</tbody></table></section>
      <section class="card"><div class="ch">Checked by the system, whatever the agent says<span class="n">the previous version's checks, unchanged</span></div>${CHECKED.map(t => html`<div class="rl sys"><span class="i"></span><span>${t}</span></div>`)}
        <p class="small">A draft or a tweak that fails a check does not reach you. The agent is told which check and tries once more. If that fails too, the row stays as the templates wrote it, and says so; a tweet that the templates make too long for X waits for you.</p></section>
      <section class="card"><div class="ch">What only a person may do</div>${PERSON.map(x => Rl(x, "sys"))}</section>
    </div></main>`;
}
