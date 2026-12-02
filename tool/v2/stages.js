// The conversation up to the plan: the details, the product descriptions, the versions, the email as an
// email, and the debrief that turns the writer's reasons into lessons.
import { useEffect, useRef, useState } from "preact/hooks";
import { html, Agent, Me, Say, Copy, Diff, Findings, longDay, isSettled } from "./util.js";

export const STAGE_NAMES = { details: "Details", descriptions: "Descriptions", versions: "Versions", email: "Email", debrief: "Debrief", plan: "Plan", done: "Written" };
const PARTS = [["opener", "Opener"], ["qualifier", "A few words after the frame"], ["hook", "Story"], ["making", "Production"]];

const show = (f) => f.key === "launch_at" || f.key === "closes_at" ? longDay(f.value) : f.key === "mechanic" ? (f.value === "draw" ? "Draw" : "Timed") : String(f.value ?? "");

function DetailsCard({ rel, open }) {
  const v = rel.view, [form, setForm] = useState(false), [vals, setVals] = useState({});
  const fields = v.fields.filter(f => f.key !== "bio" && f.key !== "quote");
  const need = fields.filter(f => v.details.missing.includes(f.key));
  const half = Math.ceil(fields.length / 2);
  const save = async () => { const changed = Object.fromEntries(Object.entries(vals).filter(([k, x]) => x !== v.facts[k])); if (Object.keys(changed).length) await rel.act("details.set", { fields: changed }).catch(() => {}); setForm(false); setVals({}); };
  return html`<section class="wcard"><div class="wh">Details${need.length ? html`<span class="loz warm">${need.length} to fill</span>` : html`<span class="loz good"><span class="dot"></span>Complete</span>`}<span class="sp"></span>
      ${open ? html`<button class="sbtn quiet" onClick=${() => setForm(!form)}>${form ? "Close the form" : "Open as a form"}</button>` : null}</div>
    <div class="wb">${form ? html`<div class="kvform">${v.fields.map(f => html`<label>${f.label}
        ${f.key === "mechanic" ? html`<select value=${vals[f.key] ?? f.value} onChange=${e => setVals({ ...vals, [f.key]: e.target.value })}><option value="timed">Timed</option><option value="draw">Draw</option></select>`
        : f.key.endsWith("_at") ? html`<input type="datetime-local" value=${String(vals[f.key] ?? f.value ?? "").slice(0, 16)} onInput=${e => setVals({ ...vals, [f.key]: e.target.value })} />`
        : html`<input value=${vals[f.key] ?? f.value} onInput=${e => setVals({ ...vals, [f.key]: e.target.value })} />`}</label>`)}</div>
        <div><button class="act" onClick=${save}>Keep these</button></div>`
      : html`<div class="kv2"><div>${fields.slice(0, half).map(f => html`<div class=${"kv" + (need.includes(f) ? " need" : "")}><span class="l">${f.label}</span><span class="v">${show(f) || (need.includes(f) ? "Needed" : "–")}</span></div>`)}</div>
        <div>${fields.slice(half).map(f => html`<div class=${"kv" + (need.includes(f) ? " need" : "")}><span class="l">${f.label}</span><span class="v">${show(f) || (need.includes(f) ? "Needed" : "–")}</span></div>`)}</div></div>`}</div>
    ${open ? html`<div class="wf"><span class="small">Type what's missing below, in your own words, or open the form.</span><span class="sp"></span>
      <button class=${"act" + (need.length ? " off" : "")} disabled=${!!need.length || !!rel.busy} onClick=${() => rel.act("details.confirm").catch(() => {})}>These are right</button></div>` : null}
  </section>`;
}

// ---- the details, a section at a time: each is confirmed on its own, and what is missing is asked for one thing at a time
const CHOICES = { mechanic: [["timed", "Timed"], ["draw", "Draw"]], artist_voice: [["first person", "first person"], ["third person", "third person"]], made_at_mr: [["yes", "yes"], ["no", "no"]] };
const INTRO = { work: "Now the work.", sale: "How it is sold, and when.", support: "Is it in support of anyone? Leave this as it is if not." };

function Field({ f, vals, setVals }) {
  const value = vals[f.key] ?? f.value ?? "", set = e => setVals({ ...vals, [f.key]: e.target.value });
  return html`<label>${f.label}
    ${CHOICES[f.key] ? html`<select value=${value} onChange=${set}>${CHOICES[f.key].map(([k, l]) => html`<option value=${k}>${l}</option>`)}</select>`
    : f.key.endsWith("_at") ? html`<input type="datetime-local" value=${String(value).slice(0, 16)} onInput=${set} />`
    : html`<input value=${value} onInput=${set} />`}</label>`;
}

// a value in a card; one that has just changed is lit for a moment, so the eye finds what the answer filled in
function Val({ text, changed }) { const lit = useRef(changed && isSettled()); return html`<span class=${"v" + (lit.current ? " lit" : "")}>${text}</span>`; }

function SectionCard({ rel, sec, current }) {
  const v = rel.view, [form, setForm] = useState(false), [vals, setVals] = useState({});
  const born = useRef(false); useEffect(() => { born.current = true; }, []);        // a value is lit when it changes, not when its card first appears
  const shown = sec.fields.filter(f => (f.key !== "bio" && f.key !== "quote") || String(f.value || "").trim());
  const need = (f) => sec.missing.includes(f.key);
  const save = async () => { const changed = Object.fromEntries(Object.entries(vals).filter(([k, x]) => x !== v.facts[k])); if (Object.keys(changed).length) await rel.act("details.set", { fields: changed }).catch(() => {}); setForm(false); setVals({}); };
  const text = (f) => need(f) ? (String(f.value || "").trim() ? `${show(f)} · needed` : "Needed") : show(f) || "–";
  return html`<section class=${"wcard sec" + (current ? "" : " past")} data-section=${sec.key}><div class="wh">${sec.label}
      ${sec.missing.length ? html`<span class="loz warm">${sec.missing.length} to fill</span>` : sec.done ? html`<span class="loz good"><span class="dot"></span>Confirmed</span>` : null}<span class="sp"></span>
      ${current ? html`<button class="sbtn quiet" onClick=${() => setForm(!form)}>${form ? "Close the form" : "Open as a form"}</button>`
      : v.stage === "details" ? html`<button class="sbtn quiet" disabled=${!!rel.busy} onClick=${() => rel.act("details.reopen", { section: sec.key }).catch(() => {})}>Change</button>` : null}</div>
    <div class="wb">${form && current ? html`<div class="kvform">${sec.fields.map(f => html`<${Field} f=${f} vals=${vals} setVals=${setVals} />`)}</div>
        <div><button class="act" onClick=${save}>Keep these</button></div>`
      : html`<div class="kv2">${shown.map(f => html`<div class=${"kv" + (need(f) ? " need" : "")} key=${f.key}><span class="l">${f.label}</span><${Val} key=${text(f)} text=${text(f)} changed=${born.current} /></div>`)}</div>`}</div>
  </section>`;
}

// The details as one conversation. Each turn has a key that stays the same as it moves from "being asked"
// to "asked and answered", so nothing is drawn twice: the question stays where it was, and the answer
// the writer has just sent stays where they saw it appear.
function Details({ rel }) {
  const v = rel.view, d = v.details, at = d.sections.findIndex(x => x.key === d.current);
  const upTo = d.sections.slice(0, at < 0 ? d.sections.length : at + 1);
  const out = [];
  for (const [i, sec] of upTo.entries()) {
    const current = sec.key === d.current, k = sec.key;
    const none = k === "support" && !sec.fields.some(f => String(f.value || "").trim());
    const seen = {}, nth = (t) => (seen[t] = (seen[t] || 0) + 1);
    let mine = 0;
    out.push(html`<${Agent} key=${"i:" + k}><${Say} text=${i === 0 ? `${v.campaign.name}. I've taken what I can from the campaign in Notion. We'll go through the details a section at a time, starting with the artist.` : INTRO[k]} />
      <${SectionCard} rel=${rel} sec=${sec} current=${current} /></${Agent}>`);
    for (const t of (v.thread || []).filter(t => t.stage === "details" && t.section === k))
      out.push(t.who === "me" ? html`<${Me} key=${`m:${k}:${mine++}`}>${t.text}</${Me}>` : html`<${Agent} key=${`a:${k}:${t.text}:${nth(t.text)}`}><${Say} text=${t.text} /></${Agent}>`);
    const ask = current && d.ask ? d.ask.question : none ? "Say who it supports, or tell me it's no one." : "Is that right?";
    const go = (action, args, say) => () => rel.act(action, args, { say }).catch(() => {});
    out.push(html`<${Agent} key=${`a:${k}:${ask}:${nth(ask)}`}><${Say} text=${ask} cls=${current ? "ask" : ""} />
      ${!current || rel.busy ? null : d.ask ? (d.ask.stand_in ? html`<div class="choices"><button class="sbtn" onClick=${go("details.keep", { key: d.ask.key }, `Leave it as ${d.ask.stand_in} for now.`)}>Leave it as ${d.ask.stand_in} for now</button></div>` : null)
        : html`<div class="choices"><button class="act" onClick=${go("details.confirm", { section: k }, none ? "No one." : "That's right.")}>${none ? "No one" : "That's right"}</button></div>`}</${Agent}>`);
    if (sec.done) out.push(html`<${Me} key=${`m:${k}:${mine}`}>${none ? "No one." : "That's right."}</${Me}>`);
    else if (current && rel.pending) out.push(html`<${Me} key=${`m:${k}:${mine}`} pending>${rel.pending}</${Me}>`);
  }
  return out;
}

function Descriptions({ rel, open }) {
  const v = rel.view, titles = v.fields && [v.facts.title_1, ...Array.from({ length: Math.max(0, (v.facts.artworks || 1) - 1) }, (_, i) => v.facts[`title_${i + 2}`] || `Work ${i + 2}`)];
  const pages = [v.page, ...(v.page.more || [])];
  const [vals, setVals] = useState(() => titles.map((_, i) => ({ description: (pages[i] || {}).description || "", medium: (pages[i] || {}).medium || "" })));
  const set = (i, k, x) => setVals(vals.map((p, j) => j === i ? { ...p, [k]: x } : p));
  const go = async () => {
    try { await rel.act("pages.set", { page: { ...vals[0], more: vals.slice(1) } }); await rel.act("versions.suggest"); } catch (_) {}
  };
  if (!open) return html`<section class="wcard"><div class="wh">Product descriptions<span class="n">${pages.filter(p => p.description).length} of ${titles.length}</span></div>
    <div class="wb"><p class="copy dim">${(v.page.description || "").slice(0, 220)}${(v.page.description || "").length > 220 ? "…" : ""}</p></div></section>`;
  return html`<section class="wcard"><div class="wh">Product descriptions<span class="n">the versions are written from these and the details only</span></div>
    <div class="wb">${titles.map((t, i) => html`<div style="display:flex;flex-direction:column;gap:6px">
      <span class="small"><b style="font-weight:500;color:var(--ink)">${t || "The work"}</b>: the product page's description, then its medium</span>
      <textarea class="ed" rows="5" value=${vals[i].description} onInput=${e => set(i, "description", e.target.value)} placeholder="Paste the product page's description"></textarea>
      <textarea class="ed" rows="2" value=${vals[i].medium} onInput=${e => set(i, "medium", e.target.value)} placeholder="Paste its medium, as the page gives it"></textarea></div>`)}</div>
    <div class="wf"><span class="sp"></span><button class=${"act" + (vals[0].description.trim() ? "" : " off")} disabled=${!vals[0].description.trim() || !!rel.busy} onClick=${go}>Write three versions</button></div></section>`;
}

function Version({ rel, x, chosen, open }) {
  const parts = [["Opener", x.opener], ["Story", x.hook], ["Production", x.making], ...x.cards.map((c, i) => [x.cards.length > 1 ? `Card ${i + 1}` : "Card", c])];
  return html`<section class="wcard" aria-label=${"Version " + x.label}><div class="wh">${x.label}<span class="n">${x.angle}</span><span class="sp"></span>
      ${chosen ? html`<span class="loz good"><span class="dot"></span>Chosen</span>` : open ? html`<button class="sbtn" onClick=${() => rel.act("versions.choose", { id: x.id }).catch(() => {})}>Work with this one</button>` : null}</div>
    <div class="wb">${parts.map(([g, t]) => html`<div class="vp"><span class="g">${g}</span><span class="x">${t}</span></div>`)}</div></section>`;
}

function Versions({ rel, open }) {
  const v = rel.view, [angle, setAngle] = useState("");
  return html`<${Agent}><${Say} text=${v.versions.length ? `${v.versions.length === 3 ? "Three versions" : v.versions.length + " versions"}, each a different way in. They are written from the details and the product descriptions only, and each has passed the house's rules.` : "None of the versions passed the rules. Ask for three more."} />
    ${v.versions.map(x => html`<${Version} rel=${rel} x=${x} chosen=${v.chosen === x.id} open=${open} />`)}
    ${open ? html`<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
      <button class="sbtn" disabled=${!!rel.busy} onClick=${() => rel.act("versions.more").catch(() => {})}>Three more</button>
      <input class="ed" style="flex:1;min-width:200px" placeholder="Or one more, to an angle of your own" value=${angle} onInput=${e => setAngle(e.target.value)} />
      <button class="sbtn" disabled=${!angle.trim() || !!rel.busy} onClick=${() => rel.act("versions.like", { angle }).then(() => setAngle("")).catch(() => {})}>Write it</button>
      <button class="sbtn quiet" onClick=${() => rel.act("versions.choose", { id: "own" }).catch(() => {})}>I'll write it myself</button></div>` : null}</${Agent}>`;
}

function Email({ rel, open }) {
  const v = rel.view, b = v.blocks, n = v.facts.artworks || 1;
  const keys = PARTS.filter(([k]) => k !== "qualifier" || !v.email.opener).concat(Array.from({ length: n }, (_, i) => [`card_${i + 1}`, n > 1 ? `Card: ${v.facts[`title_${i + 1}`] || i + 1}` : "Card"]));
  const [vals, setVals] = useState({}), [confirm, setConfirm] = useState(null);
  const save = (k) => { if (vals[k] !== undefined && vals[k] !== b[k]) rel.act("email.set", { parts: { [k]: vals[k] } }).catch(() => {}); };
  const done = async (c) => {
    try { await rel.act("email.done", { confirm: c || [] }); setConfirm(null); }
    catch (e) { if (e.findings) setConfirm(e.findings); }
  };
  return html`<${Agent}><${Say} text=${open ? "Here it is as the email. The parts that are yours are open to edit; the rest the templates fill in from the details." : "The email, as you finished it."} />
    <article class="sheet" aria-label="The announcement email"><div class="zone" aria-label="Yours to write">${keys.map(([k, label]) => html`<div class="er mine"><span class="g">${label}</span>
      <span class="x">${open ? html`<textarea class="ed" rows=${k === "qualifier" ? 1 : 3} value=${vals[k] ?? b[k]} onInput=${e => setVals({ ...vals, [k]: e.target.value })} onBlur=${() => save(k)}
        placeholder=${k === "opener" && !b.opener ? "Blank: the house's frame opens the email" : k === "qualifier" ? "Blank, or a few words after the edition phrase" : ""}></textarea>
        <${Findings} items=${(v.email_checks || {})[k]} />` : html`<span>${b[k]}</span>`}</span></div>`)}</div></article>
    ${confirm ? html`<p class="err">Your email breaks ${confirm.length === 1 ? "a rule" : confirm.length + " rules"}:</p><${Findings} items=${confirm} />` : null}
    ${open ? html`<div style="display:flex;gap:8px"><button class="act" disabled=${!!rel.busy} onClick=${() => done(confirm && confirm.map(f => f.rule))}>${confirm ? "Finish it anyway" : "I'm done editing"}</button></div>` : null}</${Agent}>`;
}

function Change({ rel, c, i, open }) {
  const [reason, setReason] = useState(""), [lesson, setLesson] = useState(null), [reach, setReach] = useState("artist");
  const label = c.part === "hook" ? "Story" : c.part === "making" ? "Production" : c.part.replace("_", " ").replace(/^./, s => s.toUpperCase());
  return html`<section class="wcard" aria-label=${"Your change to the " + label.toLowerCase()}><div class="wh">${label}<span class="n">${c.status === "skipped" ? "no reason given" : ""}</span></div>
      <div class="wb"><${Diff} was=${c.was} now=${c.now} /></div></section>
    ${c.reason ? html`<${Say} text=${c.reason} />` : c.question ? html`<${Say} text=${c.question} />` : null}
    ${open && c.status === "open" ? html`<div style="display:flex;gap:8px"><input class="ed" style="flex:1" placeholder="Why you changed it" value=${reason} onInput=${e => setReason(e.target.value)} />
      <button class="sbtn" disabled=${!(reason.trim() || c.reason) || !!rel.busy} onClick=${() => rel.act("debrief.answer", { i, reason: reason || c.reason }).catch(() => {})}>${reason.trim() ? "Tell the agent" : "That's it"}</button>
      <button class="sbtn quiet" onClick=${() => rel.act("debrief.skip", { i }).catch(() => {})}>Skip</button></div>` : null}
    ${c.draft ? html`<div class="mem"><p class="mt">${open ? html`<input class="ed" value=${lesson ?? c.draft.text} onInput=${e => setLesson(e.target.value)} />` : c.draft.text}</p>
      ${open ? html`<div class="row" style="display:flex;gap:8px;align-items:center"><span class="seg" aria-label="Where this applies">${[["release", "This release"], ["artist", "This artist"], ["every", "Every release"]].map(([k, l]) =>
        html`<button class=${reach === k ? "on" : ""} onClick=${() => setReach(k)}>${l}</button>`)}</span><span class="sp"></span>
        <button class="sbtn" onClick=${() => rel.act("lesson.keep", { i, text: lesson ?? c.draft.text, reach }).catch(() => {})}>Keep it</button>
        <button class="sbtn quiet" onClick=${() => rel.act("lesson.drop", { i }).catch(() => {})}>Don't keep</button></div>` : null}</div>`
      : c.lesson ? html`<p class="small">Kept, for ${reach === "every" ? "every release" : reach === "release" ? "this release" : "this artist"}.</p>` : null}`;
}

function Debrief({ rel, open }) {
  const v = rel.view, all = v.debrief || [], left = all.filter(c => c.status === "open" || c.draft);
  return html`<${Agent}><${Say} text=${all.length === 1 ? "You changed one thing in my draft. Why you changed it is what I learn from, for every writer." : `You changed ${all.length} things in my draft. Why you changed them is what I learn from, for every writer.`} />
    ${all.map((c, i) => html`<${Change} rel=${rel} c=${c} i=${i} open=${open} />`)}
    ${open ? html`<div><button class=${"act" + (left.length ? " off" : "")} disabled=${!!rel.busy} onClick=${() => rel.act("debrief.done").catch(() => {})}>${left.length ? "Go on to the plan anyway" : "Go on to the plan"}</button></div>` : null}</${Agent}>`;
}

export function Stages({ rel, setReplies }) {
  const v = rel.view, s = v.stage;
  const past = (k) => ["details", "descriptions", "versions", "email", "debrief", "plan", "done"].indexOf(s) > ["details", "descriptions", "versions", "email", "debrief", "plan", "done"].indexOf(k);
  useEffect(() => {
    const r = { details: [],
      versions: [{ label: "Three more", do: () => rel.act("versions.more").catch(() => {}) }, { label: "I'll write it myself", do: () => rel.act("versions.choose", { id: "own" }).catch(() => {}) }],
      debrief: [{ label: "Go on to the plan", do: () => rel.act("debrief.done").catch(() => {}) }] }[s];
    if (s !== "plan" && s !== "done") setReplies(r || []);
  }, [s]);
  useEffect(() => { if (s === "plan" && !v.built_at && !rel.busy) rel.act("plan.build", {}).catch(() => {}); }, [s, !!v.built_at]);
  return html`
    ${s === "details" ? html`<${Details} rel=${rel} />` : html`<${Agent}><p class="say">${v.campaign.name}. The details, from the campaign in Notion and from you:</p>
      <${DetailsCard} rel=${rel} open=${false} /></${Agent}>`}
    ${s !== "details" ? html`<${Me}>These are right.</${Me}><${Agent}><${Say} text=${s === "descriptions" ? "Now the product descriptions: paste each work's page as it is, and I'll write the email from them and the details." : "The product descriptions:"} />
      <${Descriptions} rel=${rel} open=${s === "descriptions"} /></${Agent}>` : null}
    ${v.versions && v.versions.length && (s === "versions" || past("versions")) ? html`<${Versions} rel=${rel} open=${s === "versions"} />` : null}
    ${v.chosen && (s === "email" || past("email")) ? html`<${Me}>${v.chosen === "own" ? "I'll write it myself." : `I'll work with ${(v.versions.find(x => x.id === v.chosen) || {}).label}.`}</${Me}><${Email} rel=${rel} open=${s === "email"} />` : null}
    ${(v.debrief || []).length && (s === "debrief" || past("debrief")) ? html`<${Me}>I'm done editing.</${Me}><${Debrief} rel=${rel} open=${s === "debrief"} />` : null}
  `;
}
