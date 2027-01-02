// Every wizard and multi-step flow by keyboard alone (owner, 27 November 2026), one task per path. The registry is
// tools/a11y/wizards.json and tools/check-wizard-coverage.py fails when a flow in it has no task here or in tasks.mjs.
// Each task: reach every control by Tab and Shift+Tab in the visible order with a visible ring and no trap, Enter and
// Space act, focus lands on the new step's heading after each step, Escape closes a slide-out or dialog and returns focus to
// its opener, an error moves focus to the error. After each step: axe and the voice-control name check on that step.
// Waits are for a heading or a focus, never a fixed sleep. tools/a11y.sh runs it with TASKS=1 (after tasks.mjs) or WIZARDS=1.
import fs from "fs";
import { start } from "./kit.mjs";

const { base, page, check, focus, settle, tabTo, signIn, open, focusOn, tabOrder, scan, finish } = await start();
await signIn();

// Walks a wizard drawn by wizardFrame (settings-core.js): the step list, "Step n of m", the heading #wiz-h, the step's own
// controls and Back, Skip this step and Continue. It leaves each step by Skip (or Continue when the step cannot be skipped)
// with the keyboard, and stops at the last step or after `most` steps.
async function walk(id, name, { most = 40, scanEach = true } = {}) {
  const seen = [];
  for (let i = 0; i < most; i++) {
    const h = await page.waitForSelector("#wiz-h", { timeout: 10000 }).catch(() => null);
    if (!h) { check(id, `${name}: a step heading is on screen`, false, `after ${seen.length} steps`); break; }
    const title = (await h.textContent()).trim();
    if (seen.includes(title)) { check(id, `${name}: no step comes round twice`, false, title); break; }
    seen.push(title);
    const label = `${name}, step ${seen.length} (${title.slice(0, 40)})`;
    // The step is ready when Continue can be used (it waits while the step loads); focus is judged then, not before.
    await page.waitForFunction(() => { const c = [...document.querySelectorAll("main .wizard__foot .btn")].find((b) => /^(Continue|Go to Apps|Write the files|Start copying)/.test(b.textContent)); return !c || !c.disabled; }, null, { timeout: 8000 }).catch(() => {});
    await settle();
    const now = await focusOn((e) => !!e && e !== document.body, 3000);
    check(id, `${label}: focus is on the step's heading or its first control`, now.id === "wiz-h" || (now.inMain && !now.lost), JSON.stringify(now));
    await page.evaluate(() => document.getElementById("wiz-h").focus());
    await tabOrder(id, label, "main", { start: "#wiz-h" });
    if (scanEach) await scan(id, label);
    const last = await page.evaluate(() => !![...document.querySelectorAll("main .wizard__foot button")].find((b) => /^(Go to Apps|Finish|Done|Start copying)/.test(b.textContent)));
    // Leave by keyboard: Skip this step if there is one, else Continue.
    const next = await tabTo((f) => f.tag === "BUTTON" && /^(Skip this step|Continue|Go to Apps|Start copying)/.test(f.text), 60);
    if (!next) { check(id, `${name}: Tab reaches the button that leaves step ${seen.length}`, false, title); break; }
    if (last || /^(Go to Apps|Start copying)/.test(next.text)) break;
    await page.keyboard.press("Enter");
    await page.waitForFunction((t) => document.getElementById("wiz-h")?.textContent.trim() !== t, title, { timeout: 8000 }).catch(() => {});
    await settle();
  }
  check(id, `${name}: ${seen.length} steps reached by keyboard`, seen.length >= 2, seen.join(" > "));
  return seen;
}

// A dialog or slide-out opened by Enter on its opener: focus goes in, the Tab order is walked and axe scans it, and Escape
// closes it and gives focus back to the opener (matched by its words).
async function panelTask(id, name, { page: url, opener, opened = null, scope = "#side-panel, dialog[open]", back = null, ready = null }) {
  await open(url);
  const b = page.getByRole("button", { name: opener }).first();
  if (!(await b.count())) { check(id, `${name}: the opener is on the page`, false, String(opener)); return; }
  const text = (await b.textContent()).trim().replace(/\s+/g, " ");
  await b.focus();
  await page.keyboard.press("Enter");
  const inside = await focusOn((e) => !!e && !!e.closest("#side-panel, dialog[open]"));
  check(id, `${name}: Enter opens it and focus goes inside`, inside.inPanel, JSON.stringify(inside));
  await settle();  // B8: the slide-out fills in after it opens; a control drawn again during the walk counted as a new stop (T-ADD)
  if (ready) await page.locator(ready).first().waitFor({ timeout: 8000 }).catch(() => {});  // DASH-1005: its lists and Add button are ready before the walk
  if (opened) check(id, `${name}: it opens at the right place`, opened.test(await page.evaluate(() => document.querySelector("#side-panel, dialog[open]")?.innerText || "")), "");
  await page.evaluate((sc) => { document.querySelector(sc).setAttribute("data-wizard-scope", ""); }, scope);
  await tabOrder(id, name, "[data-wizard-scope]", { modal: true, start: null });
  await scan(id, name);
  await page.keyboard.press("Escape");
  const out = await focusOn((e) => !!e && !e.closest("#side-panel, dialog[open]"));
  const want = back || new RegExp("^" + text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  check(id, `${name}: Escape closes it and focus goes back to the opener`, want.test(out.text) && !out.inPanel, JSON.stringify(out));
}

// T-SETUP The set-up guide: every step in order by keyboard.
await open("setup-guide.html");
await walk("T-SETUP", "Set-up guide");

// T-BRING Bring in media: the four parts, each by Continue.
await open("bring-in.html?part=bring-sources");
await walk("T-BRING", "Bring in media", { most: 6 });

// T-SITEWIZ Add a site step by step (DASH-936): the password, choose a cookie site, the account, an empty cookie (the error takes
// focus), a made-up cookie, the three checks, Check your answers and the end, each step by keyboard. Made-up data only.
await open("settings-add-site.html");
await page.evaluate(() => api("/api/reelix/admin/visit/forget", { method: "POST", body: {} })).catch(() => {});
await page.reload();
await settle();
await page.locator("#rx-password").waitFor({ timeout: 10000 }).catch(() => {});
await page.keyboard.type("made-up");
await page.keyboard.press("Enter");
await page.locator("#sw-q").waitFor({ timeout: 15000 }).catch(() => {});
await page.locator("#sw-q").fill("Example Cookie");
await page.locator("label.option-card", { hasText: "Example Cookie" }).first().click();
await seeStep("T-SITEWIZ", "Add a site: choose the site");
await page.getByRole("button", { name: /^Continue/ }).click();
await page.waitForFunction(() => /account at/.test(document.getElementById("wiz-h")?.textContent || ""), null, { timeout: 8000 }).catch(() => {});
await seeStep("T-SITEWIZ", "Add a site: your account");
await page.getByRole("button", { name: /^Continue/ }).click();
await page.waitForFunction(() => /cookie/i.test(document.getElementById("wiz-h")?.textContent || ""), null, { timeout: 8000 }).catch(() => {});
await seeStep("T-SITEWIZ", "Add a site: copy your cookie");
await page.getByRole("button", { name: /^Test the cookie/ }).click();
const empty = await focusOn((e) => !!e && e.id === "sw-cookie", 3000);
check("T-SITEWIZ", "an empty cookie sends focus to the cookie box with the error said", empty.id === "sw-cookie" && (await page.locator("#sw-cookie").getAttribute("aria-invalid")) === "true", JSON.stringify(empty));
await page.locator("#sw-cookie").fill("examplecookie=made-up; remember=made-up");
await page.getByRole("button", { name: /^Test the cookie/ }).click();
await page.getByText("All three checks passed").first().waitFor({ timeout: 15000 }).catch(() => {});
check("T-SITEWIZ", "the test says all three checks passed, in a live region", await page.locator("[aria-live=polite] .check-list li").count() === 3, "");
await scan("T-SITEWIZ", "Add a site: cookie tested");
await page.getByRole("button", { name: /^Continue/ }).click();
await page.waitForFunction(() => /^Testing/.test(document.getElementById("wiz-h")?.textContent || ""), null, { timeout: 8000 }).catch(() => {});
await page.getByText("is ready").first().waitFor({ timeout: 15000 }).catch(() => {});
await seeStep("T-SITEWIZ", "Add a site: test the site");
await page.getByRole("button", { name: /^Continue/ }).click();
await page.waitForFunction(() => /Check your answers/.test(document.getElementById("wiz-h")?.textContent || ""), null, { timeout: 8000 }).catch(() => {});
await seeStep("T-SITEWIZ", "Add a site: check your answers");
await page.getByRole("button", { name: /^Add Example Cookie/ }).click();
await page.locator("#sw-done-h").waitFor({ timeout: 15000 }).catch(() => {});
const end = await focus();
check("T-SITEWIZ", "after the site is added, focus is on the end heading", end.id === "sw-done-h", JSON.stringify(end));
await scan("T-SITEWIZ", "Add a site: done");

async function seeStep(id, label) {
  await page.waitForSelector("#wiz-h", { timeout: 10000 }).catch(() => {});
  await settle();
  const now = await focusOn((e) => !!e && e !== document.body, 3000);
  check(id, `${label}: focus is on the step's heading or its first control`, now.id === "wiz-h" || (now.inMain && !now.lost), JSON.stringify(now));
  await page.evaluate(() => document.getElementById("wiz-h").focus());
  await tabOrder(id, label, "main", { start: "#wiz-h" });
  await scan(id, label);
  await page.evaluate(() => document.getElementById("wiz-h").focus());
}

// T-UPGRADE The upgrade guide after an update that brings choices (the made-up answer says there is one).
await page.route("**/api/releases", async (route) => {
  const r = await route.fetch(); const j = await r.json();
  await route.fulfill({ response: r, json: { ...j, pending: { from: "0.39.0", to: "9.9.9", review: ["storage", "keys", "hours", "alerts", "preset"],
    releases: [{ version: "9.9.9", date: "27 November 2026", added: [["A new thing", "It does a thing."]], settings: "Nothing in your settings changes." }] } } });
});
await open("upgrade.html");
await walk("T-UPGRADE", "Upgrade guide", { most: 8 });
await page.unroute("**/api/releases");

// T-FIRSTPW The first password with the set-up code: errors move focus to the field they are about, one at a time.
await page.route("**/api/session*", async (route) => {
  const r = await route.fetch(); const j = await r.json();
  await route.fulfill({ response: r, json: { ...j, needs_setup: true, signed_in: false, site_name: j.site_name || "Starboard" } });
});
await open("setup.html");
await page.waitForSelector("#login-form [name=token]", { timeout: 8000 }).catch(() => {});
// The page wires the form when the session answer arrives and then fills the dashboard name: wait for that, not a time.
await page.waitForFunction(() => !!document.querySelector("#login-form [name=site_name]")?.value, null, { timeout: 8000 }).catch(() => {});
await scan("T-FIRSTPW", "Create your password");
await tabOrder("T-FIRSTPW", "Create your password", "main", { start: "#login-form [name=token]" });
await page.locator("#login-form [name=token]").focus();
await page.keyboard.press("Enter");
await page.waitForSelector("#token-error:not([hidden])", { timeout: 5000 }).catch(() => {});
const e1 = await focusOn((e) => e?.name === "token");
check("T-FIRSTPW", "Enter with no set-up code puts focus on that field, with its error beside it", e1.name === "token" && await page.evaluate(() => document.querySelector("#login-form [name=token]").getAttribute("aria-invalid") === "true"), JSON.stringify(e1));
await page.locator("#login-form [name=token]").fill("ABCD-1234");
await page.locator("#login-form [name=password]").fill("short");
await page.locator("#login-form [name=password]").press("Enter");
const e2 = await focusOn((e) => e?.name === "password");
check("T-FIRSTPW", "a short password puts focus on the password field", e2.name === "password", JSON.stringify(e2));
await page.unroute("**/api/session*");

// T-RESTORE Restore your settings (DASH-630): the shared wizard (part wizard-steps) on Settings, Updates, Restore. By keyboard
// alone: Continue lands on the next question's heading, the browser's Back goes to the step before, Change on Check your
// answers goes to that question and then straight back, the confirm button names the action, and a missing password or a
// missing file shows the error summary "There is a problem" with focus on it. Nothing is restored. axe scans each step.
await open("settings-general-backup.html#rs-copies-h");
await page.waitForSelector(".wizard[data-wizard=restore-settings] .wizard__q", { timeout: 10000 }).catch(() => {});
const rsQ = () => focusOn((e) => !!e?.classList?.contains("wizard__q"));
const rsGoOn = async () => { const b = await tabTo((f) => f.tag === "BUTTON" && /^(Continue|Check your answers)$/.test(f.text), 60); if (b) await page.keyboard.press("Enter"); return b; };
const rsSummary = () => focusOn((e) => !!e?.closest?.(".error-summary"));
check("T-RESTORE", "nothing has focus on the wizard when the page opens", await page.evaluate(() => !document.querySelector(".wizard")?.contains(document.activeElement)), "");
check("T-RESTORE", "progress is shown in words", /^Step 1 of 3/.test(await page.locator(".wizard[data-wizard=restore-settings] .wizard__count").innerText()), "");
await scan("T-RESTORE", "Restore your settings, step 1");
await page.locator("input[name=restore-from][value=saved]").focus();
check("T-RESTORE", "Continue is reached by Tab", !!(await rsGoOn()), "");
const rs2 = await rsQ();
check("T-RESTORE", "focus lands on the next question's heading", /Which copy should come back/.test(rs2.text), JSON.stringify(rs2));
await scan("T-RESTORE", "Restore your settings, which copy");
await page.goBack(); await settle();
const rs1 = await rsQ();
check("T-RESTORE", "the browser's Back button goes to the step before, as it was left", /Where are the settings/.test(rs1.text) && await page.locator("input[name=restore-from][value=saved]").isChecked(), JSON.stringify(rs1));
await rsGoOn(); await rsQ();
await rsGoOn();
const rsc = await rsQ();
check("T-RESTORE", "Check your answers has focus on its heading", /Check your answers/.test(rsc.text), JSON.stringify(rsc));
check("T-RESTORE", "a row for each answer", (await page.locator(".wizard[data-wizard=restore-settings] .wizard-summary--check li").count()) === 2, "");
await scan("T-RESTORE", "Restore your settings, Check your answers");
const rsChange = await tabTo((f) => f.tag === "A" && /^Change Which copy/.test(f.text), 60);
check("T-RESTORE", "Tab reaches a Change link named for its question", !!rsChange, rsChange ? rsChange.text : "");
if (rsChange) {
  await page.keyboard.press("Enter");
  const back = await rsQ();
  check("T-RESTORE", "Change goes to that question", /Which copy should come back/.test(back.text), JSON.stringify(back));
  await rsGoOn();
  const again = await rsQ();
  check("T-RESTORE", "and then straight back to Check your answers", /Check your answers/.test(again.text), JSON.stringify(again));
}
const rsGo = await tabTo((f) => f.tag === "BUTTON" && /^Restore this copy$/.test(f.text), 60);
check("T-RESTORE", "Tab reaches the button that names the action, Restore this copy", !!rsGo, rsGo ? rsGo.text : "");
if (rsGo) {
  await page.keyboard.press("Enter");
  const e = await rsSummary();
  check("T-RESTORE", "with no password, focus goes to the error summary There is a problem", /There is a problem/.test(await page.locator(".wizard__check .error-summary").innerText()) && !e.lost, JSON.stringify(e));
  await scan("T-RESTORE", "Restore your settings, the error summary");
}
// The other way: Change Restore from to a file. Continue goes to Which file, and with no file the error summary shows.
const rsFrom = await tabTo((f) => f.tag === "A" && /^Change Restore from/.test(f.text), 60);
if (rsFrom) {
  await page.keyboard.press("Enter"); await rsQ();
  await page.locator("input[name=restore-from][value=file]").focus();
  await page.keyboard.press("Space");
  await rsGoOn();
  const wf = await focusOn((e) => !!e?.classList?.contains("wizard__q") && /Which file/.test(e.textContent));
  check("T-RESTORE", "a file asks Which file should come back", /Which file should come back/.test(wf.text), JSON.stringify(wf));
  await rsGoOn();
  await rsSummary();
  check("T-RESTORE", "with no file, the error summary links to the file field", (await page.locator("#restore-step-which .error-summary a[href='#restore-file-pick']").count()) === 1, "");
} else check("T-RESTORE", "Tab reaches Change Restore from", false, "");

// T-POOL Add a disk and Balance the files: each opens at its step heading, scans clean, and Cancel gives focus back.
for (const [opener, heading] of [[/^Add a disk/, /Choose a disk/], [/^Balance the files/, /How to balance/]]) {
  await open("system-pool.html");
  const o = page.getByRole("button", { name: opener }).first();
  const label = (await o.textContent()).trim();
  await o.focus(); await page.keyboard.press("Enter");
  const h = await focusOn((e) => e?.tagName === "H2" && heading.test(e.textContent));
  check("T-POOL", `${label}: focus lands on the step's heading`, heading.test(h.text) && h.tag === "H2", JSON.stringify(h));
  await scan("T-POOL", `${label}, first step`);
  const cancel = await tabTo((f) => f.tag === "BUTTON" && f.text === "Cancel", 40);
  check("T-POOL", `${label}: Tab reaches Cancel`, !!cancel);
  if (cancel) {
    await page.keyboard.press("Enter");
    // The job takes over the page, so Cancel puts focus on the page's heading (it is made focusable for that), not on a button that is drawn again.
    const back = await focusOn((e) => e?.id === "pool-title");
    check("T-POOL", `${label}: Cancel puts focus on the page heading, Pool`, back.id === "pool-title" && back.text === "Pool", JSON.stringify(back));
  }
}

// T-ADD Library: Add from a search result opens the Add slide-out; Escape returns focus to that result's Add button.
await panelTask("T-ADD", "Add slide-out", { page: "search.html?q=harbour", opener: /^Add the film Harbour Rising/, ready: "#side-panel button[type=submit]:not([disabled])" });

// T-ADD (DASH-1005) a book: both formats, then Ebook unticked by keyboard. Focus stays on the tick, the status line says what is shown,
// and the audiobook quality and folder are reached by Tab and pass axe.
await panelTask("T-ADD", "Add a book slide-out", { page: "search.html?q=harbour", opener: /^Add the book/, ready: "#side-panel button[type=submit]:not([disabled])" });
await open("search.html?q=harbour");
await page.getByRole("button", { name: /^Add the book/ }).first().focus();
await page.keyboard.press("Enter");
await page.locator("#add-ebook").waitFor({ timeout: 8000 }).catch(() => {});
await settle();
await page.locator("#add-ebook").focus();
await page.keyboard.press("Space");
await settle();
const tick = await page.evaluate(() => ({ id: document.activeElement?.id, say: document.getElementById("add-say")?.textContent, live: document.getElementById("add-say")?.getAttribute("role"),
  audioShown: !document.getElementById("add-audio-profile")?.closest(".field")?.hidden, ebookHidden: !!document.getElementById("add-profile")?.closest(".field")?.hidden }));
check("T-ADD", "unticking Ebook by keyboard keeps focus on the tick", tick.id === "add-ebook", JSON.stringify(tick));
check("T-ADD", "a status line says the audiobook quality and folder are shown", tick.say === "Showing the audiobook quality and folder" && tick.live === "status" && tick.audioShown && tick.ebookHidden, JSON.stringify(tick));
const audioStop = await tabTo((f) => f.id === "add-audio-profile", 6);
check("T-ADD", "Tab reaches the audiobook quality", !!audioStop, JSON.stringify(audioStop));
await scan("T-ADD", "Add a book slide-out, audiobook only");
await page.keyboard.press("Escape");

// T-FINDALL Library: Find all wanted counts first and asks in a dialog.
await panelTask("T-FINDALL", "Find all wanted dialog", { page: "library-films.html", opener: /^Find all wanted/ });

// T-INSTALL Install apps (apps already installed): taking over with no password puts focus on the password field.
await open("install-apps.html");
await scan("T-INSTALL", "Install apps");
await tabOrder("T-INSTALL", "Install apps", "main", { start: "#main" });
const take = page.getByRole("button", { name: /^Take over my apps/ }).first();
await take.focus(); await page.keyboard.press("Enter");
const pw = await focusOn((e) => e?.tagName === "INPUT" && e.type === "password");
check("T-INSTALL", "Take over my apps with no password puts focus on the password field", pw.tag === "INPUT" && await page.evaluate(() => document.activeElement.getAttribute("aria-invalid") === "true" || !!document.activeElement.closest(".field")?.querySelector("[role=alert], .field__error:not([hidden])")), JSON.stringify(pw));

// T-WSTEPS The wizard steps that tasks.mjs already walks by key, scanned by axe and the voice-control check at each step.
await open("settings-jellyfin.html");
const sw = page.getByRole("button", { name: /^Switch with help/ }).first();
await sw.focus(); await page.keyboard.press("Enter");
await focusOn((e) => e?.id === "wizard-q-way");
await settle();
// Each step of the shared wizard, then Check your answers (DASH-630) when there is a media server to switch to
for (let step = 1; step <= 3; step++) {
  await scan("T-WSTEPS", `Switch media server, step ${step}`);
  await tabOrder("T-WSTEPS", `Switch media server, step ${step}`, "#side-panel", { modal: true, start: "#side-panel .wizard__step:not([hidden]) .wizard__q" });
  if (step === 3) break;
  const next = await tabTo((f) => f.tag === "BUTTON" && /^(Continue|Check your answers)$/.test(f.text), 20);
  if (!next) break;
  await page.keyboard.press("Enter");
  await page.waitForFunction((n) => new RegExp(`Step ${n} of 3`).test(document.getElementById("side-panel")?.innerText || ""), step + 1, { timeout: 8000 }).catch(() => {});
  await settle();
}
await page.keyboard.press("Escape");
await open("settings-general-backup.html#bk-copies-h");
await page.evaluate(() => document.querySelector("#places-add").focus());
const drive = await tabTo((f) => f.id === "place-add-drive", 10);
if (drive) {
  await page.keyboard.press("Enter");
  await focusOn((e) => e?.id === "cloud-q-signin");
  // B8: the sign-in card is drawn when the sign-in has started; walking it before that met a card drawn again mid-walk.
  await page.locator("#cloud-answer").waitFor({ timeout: 10000 }).catch(() => {});
  await settle();
  await scan("T-WSTEPS", "Connect a cloud service, sign-in step");
  await tabOrder("T-WSTEPS", "Connect a cloud service, sign-in step", "#side-panel", { modal: true, start: "#cloud-q-signin" });
  await page.keyboard.press("Escape");
}

// T-CHOOSE Choose a download (a film Starboard has not found yet): the wide slide-out of what Reelix found, best first.
await open("library-films.html");
const missing = await page.evaluate(() => { const a = [...document.querySelectorAll("a[href*='library-film.html']")]; return a.map((x) => x.getAttribute("href")); });
let chosen = null;
for (const href of missing.slice(0, 12)) {
  await page.goto(`${base}/${href.replace(/^\//, "")}`); await settle();
  if (await page.getByRole("button", { name: /^Choose a download/ }).count()) { chosen = href; break; }
}
if (chosen) await panelTask("T-CHOOSE", "Choose a download slide-out", { page: chosen.replace(/^\//, ""), opener: /^Choose a download/ });
else check("T-CHOOSE", "a film with Choose a download is in the example library", false, `${missing.length} films tried`);

// T-LOGIN2 Sign in with a two-step code (the made-up answer says a code is needed): the code field takes focus, the change is said.
await page.context().clearCookies();
await page.goto(`${base}/login.html`);
await page.route("**/api/login", (route) => route.fulfill({ json: { needs_code: true, challenge: "made-up" } }));
await page.waitForSelector("#login-form #password", { timeout: 8000 });
await page.waitForFunction(() => document.activeElement?.id === "password", null, { timeout: 5000 }).catch(() => {});
await page.locator("#login-form #password").fill("a made-up password");
await page.keyboard.press("Enter");
const code = await focusOn((e) => e?.id === "code");
check("T-LOGIN2", "after the password, focus goes to the two-step code field", code.id === "code", JSON.stringify(code));
await page.waitForFunction(() => /two-step code/i.test(document.getElementById("announcer")?.textContent || ""), null, { timeout: 3000 }).catch(() => {});
check("T-LOGIN2", "and it is said in the announcer", /two-step code/i.test(await page.locator("#announcer").innerText()), "");
await scan("T-LOGIN2", "Sign in, two-step code");
await page.keyboard.press("Enter");
const err = await focusOn((e) => e?.id === "code");
check("T-LOGIN2", "Enter with no code keeps focus on the code field", err.id === "code", JSON.stringify(err));

// T-AITOOL Connect an AI tool (DASH-655): the shared wizard drawn from markup (part wizard-steps). By keyboard alone: choose the
// tool and where it runs with the arrow keys, leave each step with Continue, land on the next question's heading, go back
// with the browser's Back, change an answer from Check your answers and come back to it, enter the password, make the key,
// and land on the result's heading with the key hidden and Copy ready. axe scans each step.
// The task before this one signed out and stubbed the sign-in answer: sign in again.
await page.unroute("**/api/login").catch(() => {});
await signIn();
await open("settings-security-ai.html");
await page.waitForSelector(".wizard[data-wizard=connect-ai-tool] .wizard__q");
const aiQHeading = () => focusOn((e) => e?.classList?.contains("wizard__q") || e?.id === "ai-done-h");
const aiRadio = async (name, value) => { await page.locator(`input[name=${name}][value=${value}]`).focus(); await page.keyboard.press("Space"); };
const aiGoOn = async () => { const b = await tabTo((f) => f.tag === "BUTTON" && /^(Continue|Check your answers)$/.test(f.text), 60); if (b) await page.keyboard.press("Enter"); return b; };
await scan("T-AITOOL", "Connect an AI tool, step 1");
check("T-AITOOL", "nothing has focus on the wizard when the page opens", await page.evaluate(() => !document.querySelector(".wizard")?.contains(document.activeElement)), await page.evaluate(() => document.activeElement?.outerHTML.slice(0, 120)));
await aiRadio("tool", "claude-code");
check("T-AITOOL", "Continue is reached by Tab", !!(await aiGoOn()), "");
const h2 = await aiQHeading();
check("T-AITOOL", "focus lands on the next question's heading", /Where does the AI tool run/.test(h2.text), JSON.stringify(h2));
await page.goBack(); await settle();
const h1 = await aiQHeading();
check("T-AITOOL", "the browser's Back button goes to the step before", /Which AI tool/.test(h1.text) && (await page.locator("input[name=tool][value=claude-code]").isChecked()), JSON.stringify(h1));
await aiGoOn(); await aiQHeading();
await scan("T-AITOOL", "Connect an AI tool, step 2");
await aiRadio("where", "here");
await aiGoOn(); await aiQHeading();
await scan("T-AITOOL", "Connect an AI tool, step 3");
await aiGoOn(); await aiQHeading();           // what it may read: the defaults are ticked
await scan("T-AITOOL", "Connect an AI tool, step 4");
const skip = await tabTo((f) => f.tag === "BUTTON" && /^Skip this step/.test(f.text), 60);
check("T-AITOOL", "an optional step has Skip this step", !!skip, "");
if (skip) await page.keyboard.press("Enter");
const h5 = await aiQHeading();
check("T-AITOOL", "Skip moves on to the name", /What do you want to call the key/.test(h5.text), JSON.stringify(h5));
await aiGoOn();
const hc = await aiQHeading();
check("T-AITOOL", "Check your answers has focus on its heading", /Check your answers/.test(hc.text), JSON.stringify(hc));
await scan("T-AITOOL", "Connect an AI tool, Check your answers");
const change = await tabTo((f) => f.tag === "A" && /^Change Where does|^Change /.test(f.text) && /Where/.test(f.text), 60);
check("T-AITOOL", "Tab reaches a Change link named for its question", !!change, change ? change.text : "");
if (change) {
  await page.keyboard.press("Enter");
  const back = await aiQHeading();
  check("T-AITOOL", "Change goes to that question", /Where does the AI tool run/.test(back.text), JSON.stringify(back));
  await aiGoOn();
  const again = await aiQHeading();
  check("T-AITOOL", "and then straight back to Check your answers", /Check your answers/.test(again.text), JSON.stringify(again));
}
await page.locator("#ai-password").fill(fs.readFileSync(process.env.PASSWORD_FILE, "utf8").trim());
const make = await tabTo((f) => f.tag === "BUTTON" && /^Turn on AI tools and make the key|^Make the key/.test(f.text), 60);
check("T-AITOOL", "Tab reaches the button that makes the key", !!make, make ? make.text : "");
if (make) {
  await page.keyboard.press("Enter");
  const done = await aiQHeading();
  check("T-AITOOL", "focus lands on the result's heading", done.id === "ai-done-h", JSON.stringify(done));
  check("T-AITOOL", "the key is hidden until Show", await page.evaluate(() => document.getElementById("ai-key-made")?.type === "password"), "");
  await scan("T-AITOOL", "Connect an AI tool, the result");
  const copyKey = await tabTo((f) => f.tag === "BUTTON" && /^Copy the key/.test(f.text), 30);
  check("T-AITOOL", "Tab reaches Copy for the key", !!copyKey, copyKey ? copyKey.text : "");
}

// T-PAGEWIZ A plug-in's page made of the shared wizard (plug-in API 1.26, the example plug-in Page parts example): Continue, the
// preview beside the step, Play preview (only when pressed), Skip, Check your answers, Change that comes back to the answers, the
// browser's Back button, and the confirm button that names its action. All by keyboard.
await open("settings-plugin.html?id=page-parts");
await page.getByRole("tab", { name: /Set up the breaks/ }).focus();
await page.keyboard.press("Enter");
await page.waitForSelector(".wizard[data-wizard] .wizard__q", { timeout: 10000 }).catch(() => {});
const wiz = ".wizard[data-wizard]";
await page.evaluate((w) => document.querySelector(`${w} .wizard__step:not([hidden]) .wizard__q`)?.focus(), wiz);
await tabOrder("T-PAGEWIZ", "Page parts wizard, first step", "[data-preview-scope]", { start: `${wiz} .wizard__step:not([hidden]) .wizard__q` });
await scan("T-PAGEWIZ", "Page parts wizard, first step");
const ai_goOn = async (n = 1) => { for (let i = 0; i < n; i++) { await tabTo((f) => f.tag === "BUTTON" && /^(Continue|Check your answers)$/.test(f.text), 60); await page.keyboard.press("Enter"); await settle(); } };
await ai_goOn(2);
check("T-PAGEWIZ", "Continue moves focus to the next question", (await focusOn((e) => !!e?.classList.contains("wizard__q"))).lost === false, "");
check("T-PAGEWIZ", "nothing plays before Play preview is pressed", (await page.locator(`${wiz} audio, ${wiz} video`).count()) === 0, "");
await page.evaluate((w) => document.querySelector(`${w} [data-preview-src]`)?.focus(), wiz);
await page.keyboard.press("Space");
await page.waitForSelector(`${wiz} audio`, { timeout: 4000 }).catch(() => {});
check("T-PAGEWIZ", "Space on Play preview puts a player in the card", (await page.locator(`${wiz} audio`).count()) === 1, "");
check("T-PAGEWIZ", "Play preview is named with the file", /Stop preview of Station title/.test(await page.locator(`${wiz} [data-preview-src]`).first().textContent()), "");
await scan("T-PAGEWIZ", "Page parts wizard, clips");
await tabTo((f) => f.tag === "BUTTON" && /^Skip this step$/.test(f.text), 60);
await page.keyboard.press("Enter"); await settle();
await ai_goOn(1);
check("T-PAGEWIZ", "Check your answers is reached", await page.locator(`${wiz} .wizard__check`).isVisible(), "");
await scan("T-PAGEWIZ", "Page parts wizard, Check your answers");
await tabTo((f) => f.tag === "A" && /^Change Style/.test(f.text), 60);
await page.keyboard.press("Enter"); await settle();
check("T-PAGEWIZ", "Change returns to that step", (await page.locator(`${wiz} .wizard__step:not([hidden])`).getAttribute("data-step")) === "style", "");
await ai_goOn(1);
check("T-PAGEWIZ", "and then to Check your answers", await page.locator(`${wiz} .wizard__check`).isVisible(), "");
await page.goBack(); await settle();
check("T-PAGEWIZ", "the browser's Back button goes to the step before", !(await page.locator(`${wiz} .wizard__check`).isVisible()), "");

// T-PAGESENT A sentence with selects: a ai_change by keyboard is saved at once, said in plain words, and focus stays on the select.
await open("settings-plugin.html?id=page-parts");
await page.getByRole("tab", { name: /In a sentence/ }).focus();
await page.keyboard.press("Enter");
await page.waitForSelector(".sentence select", { timeout: 10000 }).catch(() => {});
await scan("T-PAGESENT", "Page parts sentence");
await page.locator(".sentence select[aria-label=Clips]").focus();
await page.keyboard.press("ArrowDown");
await page.waitForFunction(() => /clips/.test(document.querySelector("[data-readback]")?.textContent || ""), null, { timeout: 4000 }).catch(() => {});
check("T-PAGESENT", "the sentence is read back in plain words", /clips/.test(await page.locator("[data-readback]").innerText()), "");
check("T-PAGESENT", "focus stays on the select that changed", (await focus()).text === "Clips", "");

// T-PAGEMORE Show more settings: the switch shows and hides the rows by keyboard, focus stays on it.
await open("settings-plugin.html?id=page-parts");
await page.getByRole("tab", { name: /Clips and music/ }).focus();
await page.keyboard.press("Enter");
await page.waitForSelector("[data-more-switch]", { timeout: 10000 }).catch(() => {});
await scan("T-PAGEMORE", "Page parts, clips and music");
await page.locator("[data-more-switch]").focus();
check("T-PAGEMORE", "the extra rows are hidden at first", (await page.locator("[data-more]:visible").count()) === 0, "");
await page.keyboard.press("Space");
check("T-PAGEMORE", "Space on Show more settings shows them", (await page.locator("[data-more]:visible").count()) > 0, "");
check("T-PAGEMORE", "focus stays on the switch", (await focus()).role === "switch", "");

// T-PLUGSETUP A plug-in's setup wizard (plug-in API 1.42, DASH-1041): Set up opens the slide-out and focus goes inside; a step that
// needs another plug-in is named for it; Continue tests the step (a polite status) and moves focus to the next step's heading; a
// required empty answer shows the error and puts focus there; Skip this step on an optional one; Check your answers and the end;
// Escape returns focus to the opener. Made-up plug-ins only.
await panelTask("T-PLUGSETUP", "Plug-in setup wizard", { page: "settings-plugin.html?id=example-user", opener: /^Set up$/, ready: "#side-panel .wizard__q" });
await open("settings-plugin.html?id=example-user");
await page.getByRole("button", { name: /^Set up$/ }).focus();
await page.keyboard.press("Enter");
await page.locator("#side-panel .wizard__q").first().waitFor({ timeout: 8000 }).catch(() => {});
await settle();
const setupNext = async () => { const b = await tabTo((f) => f.tag === "BUTTON" && /^(Continue|Check your answers)$/.test(f.text), 60); if (b) await page.keyboard.press("Enter"); await settle(); return b; };
check("T-PLUGSETUP", "the first step belongs to the plug-in that is needed, and says so", /Example owner needs this/.test(await page.locator("#side-panel").innerText()), "");
await scan("T-PLUGSETUP", "Setup wizard: first step");
await setupNext();
await page.waitForFunction(() => /Accept stations/.test(document.activeElement?.textContent || ""), null, { timeout: 8000 }).catch(() => {});
check("T-PLUGSETUP", "after Continue, focus is on the next step's heading", /Accept stations/.test((await focus()).text || ""), JSON.stringify(await focus()));
await scan("T-PLUGSETUP", "Setup wizard: a choice");
await page.locator("#side-panel input[type=radio][value=yes]").focus();
await page.keyboard.press("Space");
await setupNext();
await setupNext();
await scan("T-PLUGSETUP", "Setup wizard: the plug-in's own step");
await page.locator("#side-panel [data-wizard-act=skip]").focus();
await page.keyboard.press("Enter");
await page.waitForFunction(() => /Check your answers/.test(document.activeElement?.textContent || ""), null, { timeout: 8000 }).catch(() => {});
check("T-PLUGSETUP", "Skip this step on an optional step goes to Check your answers with focus on its heading", /Check your answers/.test((await focus()).text || ""), JSON.stringify(await focus()));
await scan("T-PLUGSETUP", "Setup wizard: check your answers");
await page.locator("#side-panel [data-wizard-act=finish]").focus();
await page.keyboard.press("Enter");
await page.locator("#side-panel [role=status], #side-panel h3").filter({ hasText: /Saved|Done/ }).first().waitFor({ timeout: 10000 }).catch(() => {});
check("T-PLUGSETUP", "at the end, focus is on the result heading and what was done is listed", /Saved|Done/.test((await focus()).text || "") && (await page.locator("#side-panel .check-list li").count()) > 0, JSON.stringify(await focus()));
await scan("T-PLUGSETUP", "Setup wizard: done");

await finish();
