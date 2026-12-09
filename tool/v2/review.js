// The plan, reviewed one piece at a time in the order it goes out: the strip pinned above, receipts for
// what is approved, the piece in front of you, the list of every piece, and Write.
import { useEffect, useState } from "preact/hooks";
import { html, Agent, Say, Copy, Findings, day, time } from "./util.js";

// where the review is: shared by the strip and the thread
const nav = { cur: 0, index: false, back: null, write: false, subs: new Set() };
const setNav = (patch) => { Object.assign(nav, patch); nav.subs.forEach(f => f({ ...nav })); };
function useNav() {
  const [s, set] = useState({ ...nav });
  useEffect(() => { nav.subs.add(set); return () => nav.subs.delete(set); }, []);
  return s;
}

const tick = (p, i, cur) => "tk" + (i === cur ? " cur" : p.status === "approved" ? " ok" : p.waiting || p.stale_edit ? " q" : p.changes.length ? " w" : "");
const name = (p) => `${p.rows[0].channel} · ${p.rows[0].name}${p.rows.length > 1 ? ` and ${p.rows.length - 1} more` : ""}`;
const KIND = { voice: ["voice", "First person"], rewrite: ["length", "Rewrite"], repetition: ["rep", "Repetition"], sense: ["sense", "Sense"] };

export function Pinbar({ rel }) {
  const n = useNav(), pieces = rel.view.pieces || [];
  const approved = pieces.filter(p => p.status === "approved").length;
  return html`<div class="pinbar" aria-label="The plan, pinned"><span style="font-weight:500;color:#1b1b1c">The plan</span>
    <button class="ticks" aria-label="The plan in a line. Open it to go to any piece" onClick=${() => setNav({ index: !n.index })}>
      <span>${pieces.map((p, i) => html`<i class=${tick(p, i, n.cur)}></i>`)}</span></button>
    <span>${approved} of ${pieces.length} approved</span><span class="sp"></span>
    ${n.back !== null && n.back !== n.cur ? html`<button class="sbtn quiet" onClick=${() => setNav({ cur: n.back, back: null, index: false })}>Back to where you were</button>` : null}
    <button class=${"sbtn quiet" + (n.index ? " on" : "")} aria-expanded=${n.index} onClick=${() => setNav({ index: !n.index })}>Go to any piece</button></div>`;
}

function Index({ pieces, cur, yours }) {
  const [q, setQ] = useState(""), [only, setOnly] = useState("all");
  useEffect(() => { const f = (e) => { if (e.key === "Escape") setNav({ index: false }); }; window.addEventListener("keydown", f); return () => window.removeEventListener("keydown", f); }, []);
  const match = (p) => (only === "all" || (only === "todo" && p.status !== "approved") || (only === "agent" && p.changes.length) || (only === "done" && p.status === "approved"))
    && (!q || (name(p) + " " + p.text).toLowerCase().includes(q.toLowerCase()));
  const groups = [];
  pieces.forEach((p, i) => { const d = p.rows[0].live_date; let g = groups[groups.length - 1]; if (!g || g.d !== d) groups.push(g = { d, items: [] }); g.items.push([p, i]); });
  const count = (f) => pieces.filter(f).length;
  return html`<section class="ixs" aria-label="Every piece in the plan">
    <div class="ixh">Every piece<span class="n">${pieces.length} to approve, ${count(p => p.status === "approved")} done</span><span class="sp"></span><span class="kc">Esc</span>
      <button class="xb" aria-label="Close the list" onClick=${() => setNav({ index: false })}></button></div>
    <label class="ixq"><input type="text" aria-label="Find a piece" placeholder="Find a piece by its channel, its name, or a word in it" value=${q} onInput=${e => setQ(e.target.value)} /></label>
    <div class="ixf">${[["all", "All"], ["todo", "To review", count(p => p.status !== "approved")], ["agent", "Changed by the agent", count(p => p.changes.length)], ["done", "Approved", count(p => p.status === "approved")]].map(([k, l, c]) =>
      html`<button class=${"pillb" + (only === k ? " on" : "")} aria-pressed=${only === k} onClick=${() => setOnly(k)}>${l}${c !== undefined ? html` <span class="c">${c}</span>` : null}</button>`)}</div>
    <div class="ixl">${groups.map(g => html`<div class="ixg">${day(g.d)}</div>${g.items.filter(([p]) => match(p)).map(([p, i]) =>
      html`<a class=${"ixr" + (i === cur ? " cur" : "")} onClick=${() => setNav({ back: nav.back ?? cur, cur: i, index: false, write: false })}><span class=${"si " + (p.status === "approved" ? "ok" : p.changes.length ? "w" : "")}></span>
        <span class="no">${p.n}</span><span class="nm">${name(p)}</span><span class="t">${p.changes.map(c => (KIND[c.kind] || [])[1]).join(", ")}</span><span class="d">${day(p.rows[0].live_date)}</span>
        <span class="s">${p.status === "approved" ? `Approved ${time(p.approved && p.approved.at)}` : p.status === "changed" ? "To approve again" : p.waiting ? "Waiting for you" : ""}</span></a>`)}`)}
      ${yours.length ? html`<div class="ixg">Left to you</div>${yours.map(r => html`<div class="ixr left"><span class="si l"></span><span class="no"></span><span class="nm">${r.channel} · ${r.name}</span><span class="t"></span><span class="d"></span><span class="s">${r.status === "unused" ? "Not made for this release" : r.status === "question" ? "Two shapes fit" : "Left to you"}</span></div>`)}` : null}
    </div></section>`;
}

function Gauge({ p }) {
  if (!p.target) return null;
  const pc = (x) => `${Math.min(100, (x / 280) * 100).toFixed(2)}%`, [lo, hi, cap] = p.target;
  return html`<div class="lenm" aria-label=${`${p.x_len} as X counts it; the target is ${lo} to ${hi}`}>
    <div class="lent"><i class="band" style=${{ left: pc(lo), width: `${((hi - lo) / 280 * 100).toFixed(2)}%` }}></i><i class="cap" style=${{ left: pc(cap) }}></i><i class="at" style=${{ left: pc(p.x_len) }}></i></div>
    <div class="lenl"><span><b>${p.x_len}</b> as X counts it</span><span class="g">our tweets run ${lo} to ${hi}</span><span class="c">never over ${cap}</span><span>X allows 280</span></div></div>`;
}

function Piece({ rel, p, i, total, prev }) {
  const [editing, setEditing] = useState(null), [confirm, setConfirm] = useState(null), [tpl, setTpl] = useState(false);
  useEffect(() => { setEditing(null); setConfirm(null); setTpl(false); }, [p.id]);
  const approve = async (c) => {
    const at = i;
    setNav({ cur: Math.min(total - 1, i + 1) });                 // on at once; the press is sent behind
    try {
      const r = await rel.act("piece.approve", { id: p.id, hash: p.hash, confirm: c || [] }); setConfirm(null);
      if (r.view.pieces.every(x => x.status === "approved")) setNav({ write: true });
    }
    catch (e) { setNav({ cur: at }); if (e.findings) setConfirm(e.findings); }
  };
  useEffect(() => {
    const f = (e) => { if (e.key === "Enter" && !e.shiftKey && !/^(TEXTAREA|INPUT|SELECT|BUTTON)$/.test(document.activeElement.tagName) && editing === null && p.status !== "approved" && !rel.busy) { e.preventDefault(); approve(); } };
    window.addEventListener("keydown", f); return () => window.removeEventListener("keydown", f);
  }, [p.id, p.hash, editing, rel.busy]);
  const kinds = p.changes.map(c => KIND[c.kind]).filter(Boolean);
  const over = p.kind === "tweet" && p.x_len > 280;
  return html`<section class="wcard" aria-label=${`Piece ${p.n} of ${total}`}>
    <div class="wh"><span class="num">${p.n} of ${total}</span>${name(p)}<span class="n">goes out ${day(p.rows[0].live_date)}</span><span class="sp"></span>
      ${p.status === "approved" ? html`<span class="loz good"><span class="dot"></span>Approved ${time(p.approved.at)}</span>` : kinds.length ? kinds.map(([c, l]) => html`<span class=${"kind " + c}>${l}</span>`) : html`<span class="loz ghost">As templated</span>`}</div>
    <div class="wb">
      ${p.stale_edit ? html`<p class="sidetx"><b>The copy under your edit changed.</b> Keep your edit, or take the new text.</p>
        <span class="small">Your edit</span><${Copy} text=${p.edit} /><span class="small">The new text</span><${Copy} text=${p.proposed} />
        <div style="display:flex;gap:8px"><button class="sbtn" onClick=${() => rel.act("piece.choose", { id: p.id, which: "mine" }).catch(() => {})}>Keep my edit</button>
          <button class="sbtn" onClick=${() => rel.act("piece.choose", { id: p.id, which: "new" }).catch(() => {})}>Take the new text</button></div>`
      : editing !== null ? html`<textarea class="ed" rows=${Math.min(18, 3 + (editing.match(/\n/g) || []).length)} value=${editing} onInput=${e => setEditing(e.target.value)}></textarea>`
      : tpl ? html`<${Copy} text=${p.template} dim=${true} />` : html`<${Copy} segments=${p.segments} />`}
      ${p.kind === "tweet" ? html`<${Gauge} p=${p} />` : null}
      ${p.changes.map(c => html`<p class="sidetx">${c.kind === "rewrite" ? html`<b>${c.why}</b> I wrote it again as a tweet, aiming at ${c.target[0]} to ${c.target[1]}.` : c.why}</p>`)}
      ${p.waiting ? html`<p class="sidetx"><b>${p.waiting.kind === "rewrite" ? "I couldn't write this tweet short enough within the rules." : "I couldn't put the story into the first person within the rules."}</b> ${over ? "It's over X's limit, so it can't be approved until you shorten it." : ""}</p><${Findings} items=${p.waiting.findings} />` : null}
      ${p.findings && p.findings.length ? html`<${Findings} items=${p.findings} />` : null}
      ${confirm ? html`<p class="err">Your edit breaks ${confirm.length === 1 ? "a rule" : confirm.length + " rules"}; approve it again to say you mean it.</p><${Findings} items=${confirm} />` : null}
      ${p.status === "changed" && p.previous ? html`<p class="small">Its text changed since you approved it, so it needs approving again.</p>` : null}
    </div>
    <div class="wf">
      ${editing !== null ? html`<span class="sp"></span><button class="sbtn quiet" onClick=${() => setEditing(null)}>Cancel</button>
        <button class="act" onClick=${() => rel.act("piece.edit", { id: p.id, text: editing }).then(() => setEditing(null)).catch(() => {})}>Keep my edit</button>`
      : html`<button class="sbtn quiet" disabled=${i === 0} onClick=${() => setNav({ cur: Math.max(0, i - 1), write: false })}>Back</button>
        <button class="sbtn quiet" onClick=${() => setTpl(!tpl)}>${tpl ? "Show the proposal" : "Show the template's version"}</button>
        ${p.previous && p.status !== "approved" ? html`<button class="sbtn quiet" onClick=${() => rel.act("piece.put_back", { id: p.id, to: "approved" }).catch(() => {})}>Put back what you approved</button>` : null}
        <span class="sp"></span><button class="sbtn" onClick=${() => setEditing(p.text)}>Edit</button>
        ${p.status === "approved" ? html`<button class="act" onClick=${() => setNav(i + 1 < total ? { cur: i + 1 } : { write: true })}>Next</button>`
        : html`<button class=${"act" + (over || p.stale_edit ? " off" : "")} disabled=${over || p.stale_edit} onClick=${() => approve(confirm && confirm.map(f => f.rule))}>${confirm ? "Approve anyway" : "Approve and next"}<span class="kc">Enter</span></button>`}`}
    </div></section>`;
}

function Write({ rel }) {
  const w = rel.view.write || {}, done = rel.view.stage === "done";
  const [result, setResult] = useState(null);
  return html`<${Agent}><${Say} text=${done && rel.view.written_at ? `Written at ${time(rel.view.written_at)}.` : w.unapproved ? `${w.unapproved} rows are waiting for a piece to be approved; they won't be written until it is. You can write what's approved now, and the rest later.` : "Every piece is approved. Nothing goes into Notion until you press Write, and you can still go back to any piece first."} />
    <section class="wcard" aria-label="Write into Copy"><div class="wh">Write into Copy<span class="n">${w.write} rows</span></div>
      <div class="wb"><div class="kv"><span class="l">To write</span><span class="v">${w.write} rows, approved</span></div>
        <div class="kv"><span class="l">Already there</span><span class="v">${w.same} rows already hold their approved text</span></div>
        <div class="kv" style="border-bottom:0"><span class="l">Someone else's copy</span><span class="v">${w.kept && w.kept.length ? "" : "None of the rows holds copy someone else wrote"}</span></div>
        ${(w.kept || []).map(k => html`<div class="kv"><span class="l">${k.channel} · ${k.name}</span><span class="v"><span class="seg"><button class="on">Keep</button>
          <button onClick=${() => rel.act("row.keep", { row: k.id, keep: false }).catch(() => {})}>Replace</button></span></span></div>`)}
        ${result ? html`<p class="small">${result.written} rows written${result.failed && result.failed.length ? `, ${result.failed.length} failed: ${result.failed.map(f => f.error).join("; ")}` : ""}.</p>` : null}</div>
      <div class="wf"><button class=${"act" + (w.write ? "" : " off")} disabled=${!w.write || !!rel.busy} onClick=${() => rel.act("write.go").then(r => setResult(r)).catch(() => {})}>Write ${w.write} rows</button>
        <span class="sp"></span><button class="sbtn quiet" onClick=${() => setNav({ index: true, write: false })}>Go back to a piece</button></div></section></${Agent}>`;
}

export function Review({ rel, setReplies, setPieceId }) {
  const n = useNav(), v = rel.view, pieces = v.pieces || [];
  const cur = Math.min(n.cur, Math.max(0, pieces.length - 1)), p = pieces[cur];
  useEffect(() => { setPieceId(p ? p.id : null); }, [p && p.id]);
  useEffect(() => { setReplies([{ label: "Show me the whole plan", do: () => setNav({ index: true }) }]); }, []);
  useEffect(() => { if (pieces.length && (v.stage === "done" || pieces.every(x => x.status === "approved"))) setNav({ write: true }); }, [pieces.length]);
  if (!pieces.length) {
    if (!v.built_at) return null;
    const note = v.rows_note || {};
    return html`<${Agent}><${Say} text=${note.unticked ? `Nothing in this campaign's plan is ticked “Needs copy”, so there is nothing to place. Its ${note.rows} rows can all be shown instead.`
      : "Nothing in this release's plan has a shape the agent can write."} />${note.unticked ? html`<div><button class="act" disabled=${!!rel.busy} onClick=${() => rel.act("plan.show_all", { on: true }).catch(() => {})}>Show every row</button></div>` : null}</${Agent}>`;
  }
  const approved = pieces.filter(x => x.status === "approved");
  const questions = (v.yours || []).filter(r => r.status === "question");
  return html`
    <${Agent}><p class="say">The plan: ${pieces.length} pieces, in the order they go out${(v.yours || []).length ? `, and ${(v.yours || []).length} rows left to you` : ""}. Nothing goes into Notion until you've approved it, and you can go back to any piece whenever you like. Grey is the house and the details, black is yours, and anything I changed is marked.</p></${Agent}>
    ${questions.map(r => html`<${Agent}><p class="say">“${r.name}” on ${r.channel} could be either of these. Which is it?</p><div style="display:flex;gap:8px">${r.choices.map(k =>
      html`<button class="sbtn" onClick=${() => rel.act("row.place", { row: r.id, shape: k, lesson: true }).catch(() => {})}>${k.split(":")[1]}</button>`)}</div></${Agent}>`)}
    ${approved.length ? html`<div class="pile">${approved.map(x => html`<a class="rc" onClick=${() => setNav({ back: cur, cur: pieces.indexOf(x), write: false })}><span class="ok"></span><span class="no">${x.n}</span><span class="nm">${name(x)}</span>
      <span class="tag">${x.changes.length ? x.changes.map(c => (KIND[c.kind] || [])[1]).join(", ") : "As templated"}</span><span class="w">${time(x.approved && x.approved.at)}</span></a>`)}</div>` : null}
    ${n.index ? html`<${Index} pieces=${pieces} cur=${cur} yours=${v.yours || []} />` : null}
    ${n.write ? html`<${Write} rel=${rel} />` : html`<${Agent}><${Piece} rel=${rel} p=${p} i=${cur} total=${pieces.length} /></${Agent}>`}
    ${approved.length && !n.write ? html`<div><button class=${approved.length === pieces.length ? "act" : "sbtn quiet"} onClick=${() => setNav({ write: true })}>${approved.length === pieces.length ? "Go on to Write" : "Write what's approved so far"}</button></div>` : null}`;
}
