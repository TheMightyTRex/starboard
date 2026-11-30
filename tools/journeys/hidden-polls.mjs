// A hidden tab asks for nothing (DASH-694). tools/hidden-polls.sh runs this against the example-data server.
// For each page: open it, run one minute of page time with the tab showing (the baseline), hide the tab (document.hidden
// true and a visibilitychange event, as a browser sends it) and run another minute, then show it again. The page's clock is
// a fake one (Playwright clock), so a minute passes in about two seconds. A request to /api or /healthz while the tab is
// hidden fails the page. A page that promises a refresh when the tab comes back (REFRESHES) must make one.
// HIDDEN_PAGES=a.html,b.html runs only those pages (to retest one that failed). Prints a table at the end.
import { chromium } from "playwright";
import fs from "fs";

const base = process.env.BASE || "http://127.0.0.1:18794";
const password = fs.readFileSync(process.env.PASSWORD_FILE, "utf8").trim();
const MINUTE = Number(process.env.MINUTE_MS || 60000);
const PAGES = ["dashboard.html", "downloads.html", "downloads-finished.html", "downloads-issues.html", "downloads-requests.html", "history.html",
  "system.html", "system-monitor.html", "system-storage.html", "system-disks.html", "system-network.html", "system-busy.html", "system-pool.html",
  "system-logs.html", "apps-services.html", "apps-updates.html", "bring-in.html", "upcoming.html", "search.html",
  "settings-general-backup.html", "settings-general-performance.html", "settings-jellyfin.html", "settings-updates.html", "settings-updates-plugins.html",
  "settings-plugins.html", "settings-plugins-catalogue.html", "settings-plugin.html?id=direct-play", "settings-plugin.html?id=picture-shrinker",
  "discover-films.html", "discover-tv.html", "library-films.html", "wanted-films.html"];
// Pages whose code promises one refresh when the tab comes back (visibilitychange).
const REFRESHES = new Set(["dashboard.html", "downloads.html", "system-monitor.html"]);
const only = (process.env.HIDDEN_PAGES || "").split(",").filter(Boolean);
const pages = only.length ? PAGES.filter((p) => only.includes(p)).concat(only.filter((p) => !PAGES.includes(p))) : PAGES;

let passed = 0, failed = 0;
const check = (id, what, ok, detail = "") => {
  if (ok) passed++; else failed++;
  console.log(`${ok ? "PASS" : "FAIL"} ${id} ${what}${!ok && detail ? `: ${detail}` : ""}`);
};

const browser = await chromium.launch();
const context = await browser.newContext({ viewport: { width: 1280, height: 860 } });
await context.addInitScript(() => {
  try { sessionStorage.setItem("starboard.setup-wizard", JSON.stringify({ opened: true })); } catch { /* fine */ }
  window.__tabHidden = false;
  Object.defineProperty(document, "hidden", { configurable: true, get: () => window.__tabHidden });
  Object.defineProperty(document, "visibilityState", { configurable: true, get: () => (window.__tabHidden ? "hidden" : "visible") });
  window.__setHidden = (h) => { window.__tabHidden = h; document.dispatchEvent(new Event("visibilitychange")); };
});
const page = await context.newPage();
await page.goto(`${base}/login.html`);
await page.fill("input[type=password]", password);
await page.keyboard.press("Enter");
await page.waitForURL(/dashboard|index/);
await context.clock.install();  // from here a minute of page time is run on demand

let asked = [];
page.on("request", (r) => { const u = new URL(r.url()); if (/^\/(api\/|healthz)/.test(u.pathname)) asked.push(`${r.method()} ${u.pathname}`); });
const run = async (ms) => { for (let i = 0; i < ms / 1000; i++) { await context.clock.runFor(1000); await page.waitForTimeout(20); } };
const take = () => { const a = asked; asked = []; return a; };
const short = (a) => [...new Set(a)].slice(0, 4).join(", ");

const rows = [];
// The helpers themselves: nothing runs while hidden, and it runs once when the tab shows.
await page.goto(`${base}/settings-general.html`, { waitUntil: "load" });
const helper = await page.evaluate(async () => {
  if (typeof whenVisible !== "function") return { error: "whenVisible is missing" };
  let calls = 0;
  window.__setHidden(true);
  whenVisible(() => { calls += 1; });
  const waited = await Promise.race([visible().then(() => "returned"), new Promise((r) => setTimeout(() => r("held"), 50))]);
  const whileHidden = calls;
  window.__setHidden(false);
  await new Promise((r) => setTimeout(r, 0));
  return { whileHidden, waited, afterShow: calls };
});
check("HID-01", "whenVisible and visible wait for the tab, then run once", !helper.error && helper.whileHidden === 0 && helper.waited === "held" && helper.afterShow === 1, JSON.stringify(helper));

const measure = async (p, label = p) => {
  take();
  await page.goto(`${base}/${p}`, { waitUntil: "load" });
  await page.waitForTimeout(1200);
  await run(3000);
  take();
  await run(MINUTE);
  const shown = take();
  await page.evaluate(() => window.__setHidden(true));
  await page.waitForTimeout(400);  // an answer already on its way is not a new request
  take();
  await run(MINUTE);
  const hidden = take();
  await page.evaluate(() => window.__setHidden(false));
  await page.waitForTimeout(1000);
  const back = take();
  rows.push({ p: label, shown: shown.length, hidden: hidden.length, back: back.length });
  check("HID-02", `${label}: no request to Starboard while the tab is hidden for a minute`, hidden.length === 0, `${hidden.length}: ${short(hidden)}`);
  if (REFRESHES.has(p.split("?")[0])) check("HID-03", `${label}: one refresh when the tab comes back`, back.length > 0, "no request after the tab showed again");
  return shown.length;
};
for (const p of pages) await measure(p);

// Pages that poll only while a job runs: the answer is made to say a job is running, so the poll starts (HID-04 checks it did).
const BUSY = [
  ["system.html", "**/api/jobs", (j) => { for (const i of j.items || []) i.status = "running"; }],
  ["system-storage.html", "**/api/usage", (j) => { j.running = true; }],
  ["settings-general-backup.html", "**/api/backup/server", (j) => { if (j.status) j.status.status = "running"; }],
];
for (const [p, glob, change] of BUSY) {
  if (only.length && !only.includes(p)) continue;
  await page.route(glob, async (route) => {
    try { const r = await route.fetch(); const j = await r.json(); change(j); await route.fulfill({ response: r, json: j }); }
    catch { await route.continue(); }
  });
  const shown = await measure(p, `${p} (a job is running)`);
  check("HID-04", `${p}: the test made the page poll while shown`, shown >= 6, `${shown} requests in a minute`);
  await page.unroute(glob);
}

console.log("\npage | requests in a minute shown | hidden | on return");
for (const r of rows) console.log(`${r.p} | ${r.shown} | ${r.hidden} | ${r.back}`);
console.log(`TOTAL | ${rows.reduce((n, r) => n + r.shown, 0)} | ${rows.reduce((n, r) => n + r.hidden, 0)} | ${rows.reduce((n, r) => n + r.back, 0)}`);
console.log(`\n== ${passed} passed, ${failed} failed`);
await browser.close();
process.exit(failed ? 1 : 0);
