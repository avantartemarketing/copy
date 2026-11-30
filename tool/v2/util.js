// What every screen shares: htm bound to Preact, the copy drawn by whose words are where, and small helpers.
import { h } from "preact";
import htm from "htm";

export const html = htm.bind(h);

export const Spark = ({ size = 12 }) => html`<svg class="icf" width=${size} height=${size} viewBox="0 0 12 12" aria-hidden="true"><path d="M6 .8 7.3 4.7 11.2 6 7.3 7.3 6 11.2 4.7 7.3.8 6l3.9-1.3z"></path></svg>`;

// a turn of the agent's, with its mark
export const Agent = ({ children }) => html`<div class="ag-turn"><span class="agmark"><${Spark} /></span><div class="ag-body">${children}</div></div>`;
export const Me = ({ children }) => html`<p class="me">${children}</p>`;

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

export const Status = ({ lines }) => lines && lines.length ? html`<div class="status" role="status">${lines.map(l => html`<span>${l}</span>`)}</div>` : null;

const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
export const day = (iso) => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso || ""); return m ? `${+m[3]} ${MONTHS[+m[2] - 1].slice(0, 3)}` : ""; };
export const longDay = (iso) => { const m = /^(\d{4})-(\d{2})-(\d{2})(?:T(\d\d:\d\d))?/.exec(iso || ""); return m ? `${+m[3]} ${MONTHS[+m[2] - 1]} ${m[1]}${m[4] ? ", " + m[4] + " UK time" : ""}` : ""; };
export const time = (iso) => (iso || "").slice(11, 16);
export const slug = (s) => (s || "").toLowerCase().normalize("NFKD").replace(/[^\w\s-]/g, "").trim().replace(/\s+/g, "-").slice(0, 60);
