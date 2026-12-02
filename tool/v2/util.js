// What every screen shares: htm bound to Preact, the copy drawn by whose words are where, and small helpers.
import { h } from "preact";
import { useEffect, useLayoutEffect, useMemo, useState } from "preact/hooks";
import htm from "htm";

export const html = htm.bind(h);

export const Spark = ({ size = 12 }) => html`<svg class="icf" width=${size} height=${size} viewBox="0 0 12 12" aria-hidden="true"><path d="M6 .8 7.3 4.7 11.2 6 7.3 7.3 6 11.2 4.7 7.3.8 6l3.9-1.3z"></path></svg>`;

// a turn of the agent's, with its mark; `busy` while it is working on an answer
export const Agent = ({ children, busy }) => html`<div class=${"ag-turn" + (busy ? " busy" : "")}><span class="agmark"><${Spark} /></span><div class="ag-body">${children}</div></div>`;
// what the writer said; `pending` from the moment it is sent until the server has it
export const Me = ({ children, pending }) => html`<p class=${"me" + (pending ? " pending" : "")}>${children}</p>`;

// ---- the conversation as it moves
// What the agent has said so far in this visit. A line it hasn't said before is written out a few words
// at a time, as an answer is when it arrives; what was there when the page opened is simply shown.
const said = new Set();
let settled = false;                                    // false while a release is first being drawn
export const settle = (on) => { settled = on; };
export const isSettled = () => settled;
const still = () => typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;

// The page keeps to the newest turn while the writer is at the bottom of it, and leaves them be once
// they have scrolled up to read something.
let stick = true;
if (typeof window !== "undefined") window.addEventListener("scroll", () => {
  const d = document.documentElement; stick = d.scrollHeight - (window.scrollY + window.innerHeight) < 180; }, { passive: true });
export const follow = (force) => { if (force) stick = true; if (!stick || typeof window === "undefined") return;
  window.scrollTo({ top: document.documentElement.scrollHeight, behavior: still() ? "auto" : "smooth" }); };

export function Say({ text, cls }) {
  const t = String(text ?? "");
  const parts = useMemo(() => t.split(/(\s+)/), [t]);
  const [shown, setShown] = useState(-1);               // -1: all of it
  useLayoutEffect(() => { setShown(settled && t && !said.has(t) && !still() ? 0 : -1); said.add(t); }, [t]);
  useEffect(() => {
    if (shown < 0) return;
    if (shown >= parts.length) { setShown(-1); follow(); return; }
    const id = setTimeout(() => setShown(shown + Math.max(2, Math.ceil(parts.length / 28))), 22);
    return () => clearTimeout(id);
  }, [shown]);
  const typing = shown >= 0;
  return html`<p class=${"say" + (cls ? " " + cls : "") + (typing ? " typing" : "")} data-typing=${typing ? "1" : null} aria-label=${typing ? t : null}>${typing ? parts.slice(0, shown).join("") : t}${typing ? html`<span class="caret"></span>` : null}</p>`;
}

// copy drawn by its provenance: grey for the house and the details, black for the writer's, marked for the agent's
export const Copy = ({ segments, text, dim }) => html`<p class=${"copy" + (dim ? " dim" : "")}>${segments
  ? segments.map(s => html`<span class=${"s-" + s.src}>${s.text}</span>`) : text}</p>`;

// a word-level diff, for showing an edit: [{t, op: "eq" | "del" | "ins"}]
export function diff(a, b) {
  const A = (a || "").split(/(\s+)/), B = (b || "").split(/(\s+)/), n = A.length, m = B.length;
  const L = Array.from({ length: n + 1 }, () => new Int32Array(m + 1));
  for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--) L[i][j] = A[i] === B[j] ? L[i + 1][j + 1] + 1 : Math.max(L[i + 1][j], L[i][j + 1]);
  const out = []; let i = 0, j = 0;
  const push = (t, op) => { const l = out[out.length - 1]; if (l && l.op === op) l.t += t; else out.push({ t, op }); };
  while (i < n && j < m) { if (A[i] === B[j]) { push(A[i], "eq"); i++; j++; } else if (L[i + 1][j] >= L[i][j + 1]) push(A[i++], "del"); else push(B[j++], "ins"); }
  while (i < n) push(A[i++], "del"); while (j < m) push(B[j++], "ins");
  return out;
}
export const Diff = ({ was, now }) => html`<p class="copy">${diff(was, now).map(d => d.op === "eq" ? d.t
  : d.op === "del" ? html`<del class="x">${d.t}</del>` : html`<ins class="x">${d.t}</ins>`)}</p>`;

export const Findings = ({ items }) => items && items.length ? html`<ul class="find">${items.map(f =>
  html`<li><span class=${f.severity === "block" ? "b" : "w"}>${f.severity === "block" ? "Breaks a rule:" : "Note:"}</span><span>${f.message}</span></li>`)}</ul>` : null;

// what the agent is doing while the writer waits: the step it is on shimmers, the ones before it sit back
export const Status = ({ lines }) => lines && lines.length ? html`<div class="status" role="status">${lines.map((l, i) => html`<span class=${i === lines.length - 1 ? "now" : "was"}>${l}</span>`)}</div>` : null;

const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
export const day = (iso) => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso || ""); return m ? `${+m[3]} ${MONTHS[+m[2] - 1].slice(0, 3)}` : ""; };
export const longDay = (iso) => { const m = /^(\d{4})-(\d{2})-(\d{2})(?:T(\d\d:\d\d))?/.exec(iso || ""); return m ? `${+m[3]} ${MONTHS[+m[2] - 1]} ${m[1]}${m[4] ? ", " + m[4] + " UK time" : ""}` : ""; };
export const time = (iso) => (iso || "").slice(11, 16);
export const slug = (s) => (s || "").toLowerCase().normalize("NFKD").replace(/[^\w\s-]/g, "").trim().replace(/\s+/g, "-").slice(0, 60);
