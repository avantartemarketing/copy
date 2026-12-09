// V2 end to end, in a real browser, on a server of its own in fake mode (no keys, no live Notion):
// Perry from the details to Write. Every piece is approved one at a time with Enter; piece 6 is
// reopened from the list, edited and approved again; the list takes the writer to piece 13; then
// Write. It checks that every row written holds the text approved for its piece, that no row left
// to the writer was touched, and that the page logged no error. Run by check.sh.
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..', '..');
const PORT = 8700 + (process.pid % 200);
const BASE = `http://127.0.0.1:${PORT}`;
const CID = '231e6526-5ca2-8092-ace7-db8733a95f55';
const perry = JSON.parse(fs.readFileSync(path.join(ROOT, 'tests/fixtures/grayson-perry-tl-26/state.json'), 'utf8'));
const py = fs.existsSync(path.join(ROOT, '.venv/bin/python')) ? path.join(ROOT, '.venv/bin/python') : 'python3';

const fail = (msg) => { throw new Error(msg); };
const sleep = (ms) => new Promise(r => setTimeout(r, ms));

async function main() {
  const server = spawn(py, ['app.py'], { cwd: ROOT, env: { ...process.env, V2_FAKES: '1', PORT: String(PORT), PYTHONDONTWRITEBYTECODE: '1' }, stdio: ['ignore', 'ignore', 'pipe'] });
  let log = ''; server.stderr.on('data', d => { log += d; });
  try {
    for (let i = 0; ; i++) { try { if ((await fetch(BASE + '/api/health')).ok) break; } catch (_) {} if (i > 50) fail('the server did not start:\n' + log); await sleep(200); }
    const b = await chromium.launch();
    const p = await b.newPage({ viewport: { width: 1360, height: 900 } });
    const errors = [];
    p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    p.on('pageerror', e => errors.push(String(e)));
    const idle = async () => { await sleep(120); await p.waitForFunction(() => !document.querySelector('[data-busy]') && !document.querySelector('[role=status]') && !document.querySelector('[data-typing]'), null, { timeout: 60000 }); await sleep(150); };
    const view = async () => (await (await fetch(`${BASE}/api/v2/c/${CID}`)).json()).view;
    const pinned = async () => (await p.locator('.pinbar > span').nth(1).innerText());

    await p.goto(`${BASE}/v2/c/${CID}/grayson-perry`, { waitUntil: 'networkidle' });
    await p.getByRole('button', { name: 'Start this release' }).click(); await idle();
    // the details, a section at a time: what is missing is asked for one thing at a time and answered in the chat
    const ask = async () => (await p.locator('.say.ask').last().innerText());
    const answer = async (text) => { await p.getByLabel('Message the agent').fill(text); await p.keyboard.press('Enter'); await idle(); };
    const right = async (name = "That's right") => { await p.locator('.choices').getByRole('button', { name }).click(); await idle(); };
    const current = async () => (await view()).details.current;
    if (await current() !== 'artist' || !/Instagram handle\?$/.test(await ask())) fail(`the details did not start by asking for the handle: ${await ask()}`);
    if (await p.getByText('The agent works within the rules, whatever you ask').count()) fail('the line under the composer is still there');
    // restart: a second press, and the conversation is back at the top with what was typed gone
    await answer('@someone-else');
    await p.getByRole('button', { name: 'Restart this release' }).click();
    await p.getByRole('button', { name: 'Cancel' }).click();
    if ((await view()).facts.handle !== 'someone-else') fail('Cancel restarted the release');
    await p.getByRole('button', { name: 'Restart this release' }).click();
    await p.getByRole('button', { name: 'Start again' }).click(); await idle();
    { const v = await view(); if (v.facts.handle || v.thread.length || v.details.current !== 'artist') fail('restart did not start the release again'); }
    if (await p.locator('.choices .act').count()) fail('a section with something missing could be confirmed');
    await answer('@' + perry.facts.handle);
    if ((await view()).facts.handle !== perry.facts.handle || await ask() !== 'Is that right?') fail('the handle typed in the chat was not kept');
    await right();
    if (await current() !== 'work' || !/name the edition\?/.test(await ask())) fail(`the work did not ask for the edition phrase: ${await ask()}`);
    await answer(perry.facts.edition_phrase);
    await p.getByRole('button', { name: 'Open as a form' }).click();
    for (const gone of ['Link', 'Signed by', 'Early access code', 'Framing code', 'Framing discount', 'Opens', 'Instagram'])
      if (await p.getByLabel(gone, { exact: true }).count()) fail(`the work's form asks for ${gone}`);
    await p.getByRole('button', { name: 'Close the form' }).click();
    await right();
    if (await current() !== 'sale') fail('the sale did not follow the work');
    await p.getByRole('button', { name: 'Open as a form' }).click();
    for (const date of ['Opens', 'Closes'])
      if (await p.getByLabel(date, { exact: true }).getAttribute('type') !== 'datetime-local') fail(`${date} is not a date picker`);
    await p.getByRole('button', { name: 'Close the form' }).click();
    await right();
    if (await current() !== 'support' || !(await p.locator('.choices').getByRole('button', { name: 'No one' }).count())) fail('the last section did not offer “No one”');
    await p.getByRole('button', { name: 'Open as a form' }).click();
    for (const [label, value] of [['In support of', perry.facts.beneficiary], ['Its Instagram', perry.facts.beneficiary_handle]]) await p.getByLabel(label, { exact: true }).fill(value);
    await p.getByRole('button', { name: 'Keep these' }).click(); await idle();
    await p.locator('.wcard.sec.past').first().getByRole('button', { name: 'Change' }).click(); await idle();      // an earlier section can be opened again
    if (await current() !== 'artist') fail('“Change” did not reopen the artist');
    await right();
    await right();
    if ((await view()).stage !== 'descriptions') fail('confirming the last section did not go on to the descriptions');
    await p.getByPlaceholder("Paste the product page's description").fill(perry.page.description);
    await p.getByPlaceholder('Paste its medium, as the page gives it').fill(perry.page.medium);
    await p.getByRole('button', { name: 'Write three versions' }).click(); await idle();
    if (await p.locator('section.wcard[aria-label^="Version"]').count() !== 3) fail('three versions were not shown');
    await p.getByRole('button', { name: 'Work with this one' }).nth(1).click(); await idle();
    const story = p.locator('.er.mine').filter({ hasText: 'Story' }).locator('textarea');
    await story.fill((await story.inputValue()).replace('drawn by hand', 'drawn by Perry')); await story.blur(); await idle();
    await p.getByRole('button', { name: "I'm done editing" }).click(); await idle();
    await p.getByPlaceholder('Why you changed it').fill("It's his own hand that makes it.");
    await p.getByRole('button', { name: 'Tell the agent' }).click(); await idle();
    await p.getByRole('button', { name: 'Keep it' }).click(); await idle();
    await p.locator('.ag-body').getByRole('button', { name: 'Go on to the plan' }).click(); await idle();
    await p.getByRole('button', { name: 'Show every row' }).click({ timeout: 60000 }); await idle();
    await p.waitForSelector('.pinbar');
    if (await pinned() !== '1 of 28 approved') fail(`the plan should open with the writer's own email approved, not "${await pinned()}"`);

    // every piece, one at a time, with Enter
    for (let n = 0; n < 40 && (await pinned()) !== '28 of 28 approved'; n++) {
      const next = p.getByRole('button', { name: /Approve and next|Next/ }).first();
      if (await next.innerText() === 'Next') await next.click(); else await p.keyboard.press('Enter');
      await idle();
    }
    if (await pinned() !== '28 of 28 approved') fail(`not every piece was approved: ${await pinned()}`);

    // piece 6, reopened from the list, edited and approved again
    await p.getByRole('button', { name: 'Go to any piece', exact: true }).click();
    await p.locator('.ixr').filter({ has: p.locator('.no', { hasText: /^6$/ }) }).click();
    await p.getByRole('button', { name: 'Edit', exact: true }).click();
    const ed = p.locator('textarea.ed').first();
    await ed.fill((await ed.inputValue()) + '\n\nOne line of my own.');
    await p.getByRole('button', { name: 'Keep my edit' }).click(); await idle();
    if (await pinned() !== '27 of 28 approved') fail('editing an approved piece should take its approval');
    await p.getByRole('button', { name: /Approve and next/ }).click(); await idle();
    if (await pinned() !== '28 of 28 approved') fail('piece 6 was not approved again');

    // to piece 13 from the list, and back to where the writer was
    await p.getByRole('button', { name: 'Go to any piece', exact: true }).click();
    await p.locator('.ixr').filter({ has: p.locator('.no', { hasText: /^13$/ }) }).click();
    if (!(await p.locator('.num').first().innerText()).startsWith('13 of 28')) fail('the list did not open piece 13');

    // Write
    await p.getByRole('button', { name: 'Go on to Write' }).click();
    await p.getByRole('button', { name: /^Write \d+ rows$/ }).click(); await idle();
    const v = await view();
    if (v.stage !== 'done') fail(`the release should be written, but it is at "${v.stage}"`);
    const writes = (await (await fetch(BASE + '/api/v2/fake/writes')).json()).writes;
    const approved = Object.fromEntries(v.pieces.flatMap(x => x.rows.map(r => [r.id, x.text.trim()])));
    if (writes.length !== Object.keys(approved).length) fail(`${writes.length} rows written, ${Object.keys(approved).length} approved`);
    for (const w of writes) if (approved[w.id] !== w.text) fail(`row ${w.id} was written with text that wasn't approved for it`);
    const left = new Set((v.yours || []).map(r => r.id));
    if (writes.some(w => left.has(w.id))) fail('a row left to the writer was written');
    if (!writes.some(w => w.text.includes('One line of my own.'))) fail("the writer's edit to piece 6 was not written");
    if (errors.length) fail('the page logged errors:\n' + errors.join('\n'));
    await b.close();
    console.log(`e2e: ok (${writes.length} rows written, ${left.size} left to the writer, 28 pieces approved)`);
  } finally {
    server.kill();
  }
}

main().catch(e => { console.error('e2e: FAILED: ' + e.message); process.exit(1); });
