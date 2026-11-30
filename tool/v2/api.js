// One reader for every call to V2's API. Actions on a release go one at a time, in order, each with the
// revision the page holds, so two presses can never cross; the long ones stream status lines first.
const json = async (res) => {
  if (res.status === 401) { location.href = "/login?" + new URLSearchParams({ next: location.pathname }); throw new Error("Signed out."); }
  let body = null;
  try { body = await res.json(); } catch (_) { body = { error: `The server answered ${res.status} without saying why.` }; }
  if (!res.ok) { const e = new Error(body.error || `The server answered ${res.status}.`); Object.assign(e, body, { status: res.status }); throw e; }
  return body;
};

export async function get(path, tries = 3) {
  for (let i = 0; ; i++) {
    try { return await json(await fetch(path, { credentials: "same-origin" })); }
    catch (e) { if (i + 1 >= tries || (e.status && e.status < 500)) throw e; await new Promise(r => setTimeout(r, 600 * (i + 1))); }
  }
}

export async function post(path, body) {
  return json(await fetch(path, { method: "POST", credentials: "same-origin", headers: { "content-type": "application/json" }, body: JSON.stringify(body || {}) }));
}

// a long action: status lines as they come, then the result, read from the stream the POST returns
export async function run(path, body, onStatus) {
  const res = await fetch(path, { method: "POST", credentials: "same-origin", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
  if (!res.ok || !res.body) return json(res);
  const reader = res.body.getReader(), dec = new TextDecoder();
  let buf = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += dec.decode(value, { stream: true });
    let cut;
    while ((cut = buf.indexOf("\n\n")) >= 0) {
      const block = buf.slice(0, cut); buf = buf.slice(cut + 2);
      const ev = (block.match(/^event: (.*)$/m) || [])[1], data = (block.match(/^data: (.*)$/m) || [])[1];
      if (!ev || !data) continue;
      const payload = JSON.parse(data);
      if (ev === "status") onStatus && onStatus(payload.text);
      if (ev === "done") return payload;
      if (ev === "error") { const e = new Error(payload.error); Object.assign(e, payload); throw e; }
    }
  }
  throw new Error("The connection closed before the answer came. Try again.");
}

const LONG = new Set(["details.read", "versions.suggest", "versions.more", "versions.like", "email.done", "debrief.answer",
  "plan.build", "plan.show_all", "row.place", "write.go", "say"]);

// the queue: each campaign's actions run one after another
const queues = {};
export function act(cid, revOf, action, args, onStatus) {
  const prev = queues[cid] || Promise.resolve();
  const next = prev.catch(() => {}).then(() => {
    const body = { rev: revOf(), action, args: args || {} };
    return LONG.has(action) ? run(`/api/v2/c/${cid}/run`, body, onStatus) : post(`/api/v2/c/${cid}/act`, body);
  });
  queues[cid] = next;
  return next;
}
