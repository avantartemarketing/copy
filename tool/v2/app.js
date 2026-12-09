// Copy Generator V2: the shell, the routes, and a release's conversation. The server keeps the release;
// this page shows it, sends the writer's presses one at a time, and moves on at once.
import { render } from "preact";
import { useEffect, useRef, useState } from "preact/hooks";
import * as api from "./api.js";
import { Learned, Rules } from "./pages.js";
import { Review, Pinbar } from "./review.js";
import { Stages, STAGE_NAMES } from "./stages.js";
import { html, Agent, Me, Say, Spark, Status, day, slug, settle, follow } from "./util.js";

const route = () => {
  const p = location.pathname.replace(/\/+$/, "");
  const m = /^\/c\/([^/]+)/.exec(p);
  if (m) return { page: "release", cid: m[1] };
  if (p === "/learned") return { page: "learned" };
  if (p === "/rules") return { page: "rules" };
  return { page: "home" };
};
export const go = (path) => { history.pushState(null, "", path); window.dispatchEvent(new Event("popstate")); };
const link = (path) => (e) => { if (e.metaKey || e.ctrlKey) return; e.preventDefault(); go(path); };

const Icon = { learned: html`<svg class="ic" width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 4.5C6.8 3.6 5.2 3.2 3 3.2v8.6c2.2 0 3.8.4 5 1.3 1.2-.9 2.8-1.3 5-1.3V3.2c-2.2 0-3.8.4-5 1.3zM8 4.5v8.6"></path></svg>`,
  rules: html`<svg class="ic" width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 2 3.5 3.8v3.9c0 2.8 1.9 5.1 4.5 6.3 2.6-1.2 4.5-3.5 4.5-6.3V3.8z"></path></svg>` };

function Sidenav({ r, camps }) {
  const groups = [["writing", "Writing now"], ["next", "Up next"], ["written", "Written"]];
  const tag = (name) => /\bLE\b/.test(name) ? "le" : "tl";
  return html`<nav class="sidenav" aria-label="Copy Generator">
    <div style="display:flex;align-items:center;gap:2px;margin-bottom:12px"><a class="nv-row" href="/" onClick=${link("/")} style="flex:1;font-weight:500"><span class="ws-mark">A</span>Copy Generator</a></div>
    <a class=${"nv-row" + (r.page === "home" ? " on" : "")} href="/" onClick=${link("/")}><${Spark} size=${16} />Agent</a>
    <a class=${"nv-row" + (r.page === "learned" ? " on" : "")} href="/learned" onClick=${link("/learned")}>${Icon.learned}What it has learned</a>
    <a class=${"nv-row" + (r.page === "rules" ? " on" : "")} href="/rules" onClick=${link("/rules")}>${Icon.rules}Rules</a>
    ${groups.map(([g, label]) => {
      const list = (camps || []).filter(c => c.group === g).slice(0, g === "written" ? 6 : 12);
      return list.length ? html`<div class="nv-gap"></div><div class="nv-head"><span class="nv-lbl">${label}</span></div>
        ${list.map(c => { const path = `/c/${c.id}/${slug(c.name)}`; return html`<a class=${"nv-row" + (r.cid === c.id ? " on" : "")} href=${path} onClick=${link(path)}>
          <span class=${"nv-tag " + tag(c.name)}>${tag(c.name).toUpperCase()}</span><span class="nm">${c.name.split(/\s+[-–]\s+/)[0]}</span><span class="nv-when">${day(c.launch)}</span></a>`; })}` : null;
    })}
    <div class="nv-gap"></div><a class="nv-row" href=${r.cid ? `/v1/c/${r.cid}` : "/v1"} style="color:var(--muted)">Previous version</a>
  </nav>`;
}

function Home({ camps, error }) {
  return html`<main class="page chat"><div class="phead"><span class="name">The agent</span><span class="sp"></span></div>
    <div class="thread"><${Agent}><${Say} text="Which release are you writing? Pick it from the campaigns in Notion, and we'll start from its details." />
      ${error ? html`<p class="err">${error}</p>` : !camps ? html`<p class="small">Reading the campaigns…</p>` : html`<div class="home-list">
        ${camps.filter(c => c.group !== "written").concat(camps.filter(c => c.group === "written").slice(0, 8)).map(c => {
          const path = `/c/${c.id}/${slug(c.name)}`;
          return html`<a href=${path} onClick=${link(path)}><b style="font-weight:500">${c.name}</b><span class="when">${c.launch ? "launches " + day(c.launch) : ""}</span></a>`; })}
      </div>`}</${Agent}></div></main>`;
}

// ------------------------------------------------------------------ one release
function useRelease(cid) {
  const blank = { view: undefined, campaign: null, error: null, status: [], busy: false, note: null, pending: null, slow: false };
  const [st, setSt] = useState(blank);
  const ref = useRef(st); ref.current = st;
  const load = async () => {
    try { const r = await api.get(`/api/v2/c/${cid}`); setSt(s => ({ ...s, view: r.view, campaign: r.campaign || (r.view && r.view.campaign), error: null })); }
    catch (e) { setSt(s => ({ ...s, error: e.message })); }
    setTimeout(() => settle(true), 400);               // from here on, what the agent says is new, and is written out
  };
  useEffect(() => { settle(false); setSt(blank); load(); }, [cid]);
  // opts.say: the writer's words for this press, shown at once and until the server has them
  const act = async (action, args, opts = {}) => {
    setSt(s => ({ ...s, busy: action, status: [], note: null, error: null, pending: opts.say || null, slow: false }));
    if (opts.say) follow(true);
    const waiting = setTimeout(() => setSt(s => (s.busy ? { ...s, slow: true } : s)), 350);   // a quick press never flashes "Working…"
    try {
      const r = await api.act(cid, () => ref.current.view.rev, action, args, (line) => setSt(s => ({ ...s, status: [...s.status, line] })));
      setSt(s => ({ ...s, view: r.view, busy: false, status: [], pending: null, slow: false }));
      return r;
    } catch (e) {
      if (e.conflict) { await load(); setSt(s => ({ ...s, busy: false, note: e.message, pending: null, slow: false })); }
      else setSt(s => ({ ...s, busy: false, status: [], pending: null, slow: false, error: opts.quiet ? s.error : e.message }));
      throw e;
    } finally { clearTimeout(waiting); }
  };
  const open = async () => { try { const r = await api.post(`/api/v2/c/${cid}/open`); setSt(s => ({ ...s, view: r.view })); } catch (e) { setSt(s => ({ ...s, error: e.message })); } };
  return { ...st, act, open, reload: load };
}

function Steps({ stage }) {
  const order = ["details", "descriptions", "versions", "email", "debrief", "plan", "done"];
  const at = order.indexOf(stage);
  const shown = [["details", "Details"], ["descriptions", "Descriptions"], ["email", "Email"], ["plan", "Plan"]];
  return html`<span class="steps" aria-label="Where this conversation has got to">${shown.map(([k, label]) => {
    const i = order.indexOf(k), done = i < at && !(k === "email" && ["versions", "email", "debrief"].includes(stage)), now = k === stage || (k === "email" && ["versions", "email", "debrief"].includes(stage)) || (k === "plan" && stage === "done");
    return html`<a class=${done ? "done" : now ? "now" : ""}><span class="d"></span>${label}</a>`; })}</span>`;
}

function Composer({ rel, pieceId, replies }) {
  const [text, setText] = useState("");
  const box = useRef(null);
  useEffect(() => { const e = box.current; if (e) { e.style.height = "auto"; e.style.height = Math.min(e.scrollHeight, 180) + "px"; } }, [text]);
  const send = async () => {
    const t = text.trim(); if (!t || rel.busy) return;
    setText("");
    try {
      if (rel.view.stage === "details") await rel.act("details.read", { reply: t }, { say: t });   // what's typed here is details
      else await rel.act("say", { text: t, piece: pieceId }, { say: t });
    } catch (_) { setText(t); }
    if (box.current) box.current.focus();
  };
  return html`<div class="composer">
    ${replies && replies.length ? html`<div class="replies">${replies.map(r => html`<button class=${"pillb" + (r.on ? " on" : "")} onClick=${r.do} disabled=${!!rel.busy}>${r.label}</button>`)}</div>` : null}
    <div class="cbox"><textarea ref=${box} rows="1" aria-label="Message the agent" placeholder=${rel.view.stage === "details" ? "Type your answer, or tell me what to change" : "Ask about this, or tell me what to change"} value=${text}
        onInput=${e => setText(e.target.value)} onKeyDown=${e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); e.stopPropagation(); send(); } }}></textarea>
      <div class="cf"><span class="sp"></span>
        <button class=${"sendr" + (text.trim() && !rel.busy ? "" : " off")} aria-label="Send" onClick=${send}><svg class="ic" width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><path d="M7 11.5v-9M3.5 6 7 2.5 10.5 6"></path></svg></button></div></div>
  </div>`;
}

// the writer's messages and the agent's answers for this step; an allowed action comes back as a button
function Exchanges({ rel, stage }) {
  const items = stage === "details" ? [] : (rel.view.thread || []).filter(t => t.stage === stage);   // the details' are drawn in their sections
  const label = { "details.confirm": "Confirm the details", "versions.suggest": "Write three versions", "versions.more": "Three more versions",
    "email.done": "Finish the email", "debrief.done": "Go on to the plan" };
  return items.map((t, i) => t.who === "me" ? html`<${Me}>${t.text}</${Me}>` : html`<${Agent}><${Say} text=${t.text || "…"} />
    ${t.kind === "action" && label[t.action] && i === items.length - 1 ? html`<div><button class="sbtn" onClick=${() => rel.act(t.action, {}).catch(() => {})}>${label[t.action]}</button></div>` : null}</${Agent}>`);
}

// Start the release's conversation again. The second press says what goes and what stays.
function Restart({ rel }) {
  const [ask, setAsk] = useState(false);
  useEffect(() => { if (!ask) return; const f = (e) => { if (e.key === "Escape") setAsk(false); }; window.addEventListener("keydown", f); return () => window.removeEventListener("keydown", f); }, [ask]);
  const go = async () => { setAsk(false); try { await rel.act("restart", {}); window.scrollTo({ top: 0 }); } catch (_) {} };
  return html`<span class="restart">
    <button class="sbtn quiet" aria-label="Restart this release" title="Start this release again" disabled=${!!rel.busy} onClick=${() => setAsk(!ask)}>
      <svg class="ic" width="13" height="13" viewBox="0 0 14 14" aria-hidden="true"><path d="M2.5 7a4.5 4.5 0 1 0 1.4-3.3M2.3 2v2.2h2.2"></path></svg>Restart</button>
    ${ask ? html`<div class="pop" role="dialog" aria-label="Restart this release">
      <p class="small"><b>Start this release again?</b> The conversation goes back to the details, as the campaign in Notion gives them now. What was typed, chosen, edited and approved here is cleared. Rows already written to the plan in Notion stay as they are.</p>
      <div class="row"><button class="sbtn" onClick=${() => setAsk(false)}>Cancel</button><button class="sbtn danger" onClick=${go}>Start again</button></div></div>` : null}
  </span>`;
}

function Release({ cid }) {
  const rel = useRelease(cid);
  const [replies, setReplies] = useState([]);
  const [pieceId, setPieceId] = useState(null);
  const v = rel.view;
  // keep to the newest turn up to the plan, which the writer moves through by its own strip and list
  const early = v && v.stage !== "plan" && v.stage !== "done";
  useEffect(() => { if (early || rel.pending) follow(); },
    [v && v.stage, v && (v.thread || []).length, v && v.details && v.details.current, v && v.details && v.details.ask && v.details.ask.key, rel.status.length, rel.slow, !!rel.busy]);
  const camp = (v && v.campaign) || rel.campaign;
  const name = camp ? camp.name.split(/\s+[-–]\s+/) : ["", ""];
  const kind = camp && /\bLE\b/.test(camp.name) ? "le" : "tl";
  return html`<main class="page chat" data-busy=${rel.busy ? "1" : null}>
    <div class="phead"><span class="name">${name[0]}</span><span class="work">${(name[1] || "").replace(/\b(TL|LE)\b.*$/, "").trim()}</span>
      ${camp ? html`<span class=${"badge " + kind}>${kind.toUpperCase()}</span>` : null}<span class="sp"></span>${v ? html`<${Steps} stage=${v.stage} />` : null}${v ? html`<${Restart} rel=${rel} />` : null}</div>
    ${v && (v.stage === "plan" || v.stage === "done") && v.pieces && v.pieces.length ? html`<${Pinbar} rel=${rel} />` : null}
    <div class="thread">
      ${rel.error ? html`<p class="err">${rel.error}</p>` : null}
      ${rel.note ? html`<p class="small">${rel.note}</p>` : null}
      ${v === undefined && !rel.error ? html`<p class="small">Reading this release…</p>` : null}
      ${v === null ? html`<${Agent}><${Say} text=${camp ? `${camp.name}. Nothing has been written for it here yet. Start from the details its campaign in Notion gives.` : ""} />
        <div><button class="act" onClick=${rel.open}>Start this release</button></div></${Agent}>` : null}
      ${v ? html`<${Stages} rel=${rel} setReplies=${setReplies} />` : null}
      ${v && (v.stage === "plan" || v.stage === "done") ? html`<${Review} rel=${rel} setReplies=${setReplies} setPieceId=${setPieceId} />` : null}
      ${v ? html`<${Exchanges} rel=${rel} stage=${v.stage} />` : null}
      ${rel.pending && v && v.stage !== "details" ? html`<${Me} pending>${rel.pending}</${Me}>` : null}
      ${rel.busy && (rel.status.length || rel.slow) ? html`<${Agent} busy><${Status} lines=${rel.status.length ? rel.status : ["Thinking…"]} /></${Agent}>` : null}
    </div>
    ${v ? html`<${Composer} rel=${rel} pieceId=${pieceId} replies=${replies} />` : null}
  </main>`;
}

function App() {
  const [r, setR] = useState(route());
  const [camps, setCamps] = useState(null);
  const [error, setError] = useState(null);
  useEffect(() => { const f = () => setR(route()); window.addEventListener("popstate", f); return () => window.removeEventListener("popstate", f); }, []);
  useEffect(() => { api.get("/api/v2/campaigns").then(b => setCamps(b.campaigns)).catch(e => setError(e.message)); }, [r.cid]);
  return html`<div class="app"><${Sidenav} r=${r} camps=${camps} />
    ${r.page === "release" ? html`<${Release} cid=${r.cid} key=${r.cid} />` : r.page === "learned" ? html`<${Learned} />` : r.page === "rules" ? html`<${Rules} />` : html`<${Home} camps=${camps} error=${error} />`}
  </div>`;
}

const root = document.getElementById("app");
root.textContent = "";                                   // the loading note goes; Preact adds to what is there
render(html`<${App} />`, root);
export { STAGE_NAMES };
