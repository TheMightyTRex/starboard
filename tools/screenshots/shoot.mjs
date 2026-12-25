// Takes every README screenshot from the example-data server (tools/screenshots.sh runs this in the
// Playwright image). Each shot: file, page, size, theme, and optionally a script to run first and a thing to
// click. Console errors are listed at the end; the run fails if a page scrolls sideways.
import { chromium } from "playwright";
import fs from "fs";

const base = process.env.BASE || "http://127.0.0.1:18792";
const out = process.env.OUT || "/out";
const password = fs.readFileSync(process.env.PASSWORD_FILE, "utf8").trim();
const top = (selector) => `window.scrollTo(0, document.querySelector(${JSON.stringify(selector)}).getBoundingClientRect().top + scrollY - 130)`;
const jellyfin = `document.querySelector("#jellyfin-panel").hidden = false;
  renderJellyfin({ configured: true, name: "Jellyfin", version: "10.11.2", restart: false, update: true, channels: 42,
    guide: { state: "Idle", finished: new Date(Date.now() - 3600e3).toISOString(), result: "Completed" },
    playing: [{ title: "The Long Field", series: "", user: "Sam", device: "Living room TV", progress: 42, paused: false, transcoding: false }],
    added: [{ title: "Harbour Street", series: "", type: "Movie", when: new Date(Date.now() - 7200e3).toISOString() }] });
  ${top("#jellyfin-panel")}`;

// System, Storage, Pool: steps through a job by pressing each step's first button (the pretend helper answers in
// about half a second). Each shot starts again from the Pool page; the last add shot carries the job out.
const wait = (ms) => `await new Promise((r) => setTimeout(r, ${ms}));`;
// A value written into a page script: JSON, with <, >, / and the two Unicode line separators escaped as well, so
// it can never end the script or start new code.
const lit = (v) => JSON.stringify(v).replace(/[<>/\u2028\u2029]/g, (c) => `\\u${c.charCodeAt(0).toString(16).padStart(4, "0")}`);
const poolSteps = (start, presses, extra = "") => `(async () => { document.querySelector(${lit(start)}).click(); ${wait(300)}
  for (let i = 0; i < ${presses}; i++) { document.querySelector("#wizard-foot .btn").click(); ${wait(2500)} } ${extra} })()`;
const poolConfirm = `document.querySelectorAll("[data-drive]").forEach((i) => { i.value = i.previousElementSibling.previousElementSibling.querySelector("strong").textContent; });
  document.querySelector("#pool-password").value = ${lit(password)}; document.querySelector("#wizard-foot .btn").click(); ${wait(4000)}`;

// Copy app settings is for an older set-up (Sonarr and Radarr), not the default install every other picture shows:
// its picture adds those apps first, as EXAMPLE_SETUP=existing does, and takes them away after.
const EXISTING = [["Example TV", "sonarr", "tv"], ["Example TV 4K", "sonarr", "tv4k"], ["Example films", "radarr", "films"]];
const addExisting = `(async () => { for (const [name, type, path] of ${lit(EXISTING)}) await api("/api/services", { method: "POST",
  body: { name, type, group: "Search and download", url: "http://127.0.0.1:" + (Number(location.port) + 1) + "/" + path, api_key: "example-key" } }); })()`;
const removeExisting = `(async () => { const names = ${lit(EXISTING.map((x) => x[0]))}; for (const s of (await api("/api/config")).services)
  if (names.includes(s.name)) await api("/api/services/" + s.id, { method: "DELETE" }); })()`;

const desk = { width: 1280, height: 860 };
const phone = { width: 390, height: 844 };
// The upgrade shots come last: they set the example server back to 0.4.0, which adds the upgrade notice.
const SHOTS = [
  { file: "apps.png", page: "index.html", ...desk },
  // What is new in Reelix: the notice once Starboard sees its version went up, then the waiting update's changes.
  { file: "reelix-notice.png", page: "index.html", ...desk, before: 'api("/api/containers")' },
  { file: "reelix-whats-new.png", page: "settings-updates.html#up-apps", ...desk, before: 'api("/api/app-changes/seen", { method: "POST", body: { app: "reelix" } })',
    run: "check()", click: '#updates button:has-text("What is new")' },
  { file: "storage.png", page: "system-storage.html", ...desk },
  { file: "storage-dark.png", page: "system-storage.html", ...desk, scheme: "dark" },
  { file: "storage-drives.png", page: "system-storage.html", ...desk, run: top("#drives-panel") },
  { file: "storage-history.png", page: "system-storage.html", width: 1280, height: 760, run: top("#growth-panel") },
  { file: "jellyfin.png", page: "system.html", width: 1280, height: 560, run: jellyfin },
  // The set-up's What to set up step: on a set-up server the page opens on what is installed, so ?wizard=1 (0.19).
  { file: "install-apps.png", page: "install-apps.html?wizard=1", ...desk,
    run: `(async () => { [...document.querySelectorAll("button")].find((b) => b.textContent.trim() === "Begin").click(); ${wait(1800)} })()` },
  { file: "your-install.png", page: "settings-install.html", ...desk },
  { file: "setup-guide.png", page: "setup-guide.html", ...desk },
  { file: "performance.png", page: "settings-general-performance.html", ...desk },
  { file: "search-new-apps.png", page: "settings.html", ...desk, click: "#find-apps" },
  { file: "release-notes.png", page: "index.html", ...desk, click: ".site-footer a[href=\"#release-notes\"]" },
  { file: "logs.png", page: "system-logs.html", ...desk, before: 'api("/api/config/general", { method: "PUT", body: { logs: { detail: "day" } } })' },
  { file: "logs-entries.png", page: "system-logs.html", ...desk, run: top("#entries-h") },
  { file: "display.png", page: "index.html", ...desk, click: "[data-display-toggle]" },
  { file: "copy-settings.png", page: "copy-settings.html", width: 1280, height: 1000, before: addExisting, click: "#copy-sections button[type=submit]",
    after: top("#copy-sections h3"), cleanup: removeExisting },
  // Copy listening progress is under Advanced settings, so the shot turns it on and puts it back (0.19 pictures).
  { file: "audiobookshelf.png", page: "settings-audiobookshelf.html", ...desk, before: 'api("/api/config/general", { method: "PUT", body: { settings_advanced: true } })',
    cleanup: 'api("/api/config/general", { method: "PUT", body: { settings_advanced: false } })' },
  { file: "logs-settings.png", page: "settings-general-backup.html#logs", width: 1280, height: 700, run: `(async () => { for (let i = 0; i < 40 && !document.querySelector("#logs h2"); i++) await new Promise((r) => setTimeout(r, 250)); ${top("#logs h2")} })()`, before: 'api("/api/config/general", { method: "PUT", body: { settings_advanced: true } })', cleanup: 'api("/api/config/general", { method: "PUT", body: { settings_advanced: false } })' },
  { file: "apps-phone.png", page: "index.html", ...phone },
  // The Library and Search from the made-up Reelix (DASH-163, DASH-162).
  { file: "library.png", page: "library-films.html", ...desk, run: '(async () => { for (let i = 0; i < 40 && !document.querySelector("#lib-wall .media-card img"); i++) await new Promise((r) => setTimeout(r, 250)); await new Promise((r) => setTimeout(r, 800)); })()' },
  { file: "library-item.png", page: "library-tv-show.html?id=8", ...desk, run: '(async () => { for (let i = 0; i < 40 && !document.querySelector("#item h1"); i++) await new Promise((r) => setTimeout(r, 250)); await new Promise((r) => setTimeout(r, 800)); })()' },
  { file: "library-search.png", page: "search.html?q=harbour", ...desk, run: '(async () => { for (let i = 0; i < 40 && !document.querySelector("#lookup [data-kind=films] button"); i++) await new Promise((r) => setTimeout(r, 250)); await new Promise((r) => setTimeout(r, 800)); })()' },
  { file: "library-phone-dark.png", page: "library-books.html", ...phone, scheme: "dark", run: '(async () => { for (let i = 0; i < 40 && !document.querySelector("#lib-wall .media-card img"); i++) await new Promise((r) => setTimeout(r, 250)); await new Promise((r) => setTimeout(r, 800)); })()' },
  { file: "storage-phone.png", page: "system-storage.html", ...phone },
  { file: "pool.png", page: "system-pool.html", ...desk },
  { file: "pool-dark.png", page: "system-pool.html", ...desk, scheme: "dark" },
  { file: "pool-phone.png", page: "system-pool.html", ...phone },
  { file: "pool-add-1-choose.png", page: "system-pool.html", ...desk, run: poolSteps("#add-drive", 0) },
  { file: "pool-add-2-role.png", page: "system-pool.html", width: 1280, height: 1250, run: poolSteps("#add-drive", 1) },
  { file: "pool-add-3-check.png", page: "system-pool.html", width: 1280, height: 1000, run: poolSteps("#add-drive", 2) },
  { file: "pool-add-4-confirm.png", page: "system-pool.html", ...desk, run: poolSteps("#add-drive", 3) },
  { file: "pool-add-5-done.png", page: "system-pool.html", width: 1280, height: 1000, run: poolSteps("#add-drive", 3, poolConfirm) },
  { file: "pool-balance-1-how.png", page: "system-pool.html", width: 1280, height: 1150, run: poolSteps("#balance", 0) },
  { file: "pool-balance-2-check.png", page: "system-pool.html", width: 1280, height: 1100, run: poolSteps("#balance", 1) },
  { file: "pool-remove-check.png", page: "system-pool.html", width: 1280, height: 1000, run: `(async () => { document.querySelector("#in-pool .btn").click(); ${wait(2500)} })()` },
  { file: "upgrade-notice.png", page: "index.html", ...desk, before: 'api("/api/config/general", { method: "PUT", body: { last_version: "0.4.0" } })' },
  { file: "upgrade-guide.png", page: "upgrade.html", ...desk },
  { file: "releases.png", page: "settings-releases.html", ...desk, upToDate: true },
  { file: "restore.png", page: "settings-general-backup.html#rs-copies-h", ...desk },
];

fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch();
const errors = [];
let failed = false;
const contexts = {};
async function pageFor(shot) {
  const key = `${shot.width}x${shot.height}-${shot.scheme || "light"}`;
  if (!contexts[key]) {
    const context = await browser.newContext({ viewport: { width: shot.width, height: shot.height }, colorScheme: shot.scheme || "light" });
    await context.addInitScript(() => { try { sessionStorage.setItem("starboard.setup-wizard", JSON.stringify({ opened: true })); } catch { /* fine */ } });  // the set-up wizard counts as seen (DASH-289)
    // Light unless chosen since DASH-479, so a dark shot chooses Dark in Display, as a person would.
    if ((shot.scheme || "light") === "dark") await context.addInitScript(() => { try { const k = "starboard.display"; localStorage.setItem(k, JSON.stringify({ ...JSON.parse(localStorage.getItem(k) || "{}"), theme: "dark" })); } catch { /* fine */ } });
    const page = await context.newPage();
    page.on("pageerror", (e) => errors.push(`${page.url()}: ${e.message}`));
    page.on("console", (m) => { if (m.type() === "error" && !/40[04]/.test(m.text())) errors.push(`${page.url()}: ${m.text()}`); });
    await page.goto(`${base}/login.html`);
    await page.fill("input[type=password]", password);
    await page.keyboard.press("Enter");
    await page.waitForURL(/dashboard|index/);
    contexts[key] = page;
  }
  return contexts[key];
}
for (const shot of SHOTS) {
  const page = await pageFor(shot);
  if (shot.before) {
    await page.goto(`${base}/index.html`, { waitUntil: "networkidle" });
    await page.evaluate(shot.before);
  }
  // upToDate: the example server always offers a newer made-up release (for the Update now pictures); this shot says it is the newest.
  const upToDate = async (route) => { const r = await route.fetch(); const j = await r.json(); j.latest = j.current; await route.fulfill({ response: r, json: j }); };
  if (shot.upToDate) await page.route("**/api/releases", upToDate);
  await page.goto(`${base}/${shot.page}`, { waitUntil: "networkidle" });
  await page.waitForTimeout(600);
  if (shot.run) { await page.evaluate(shot.run); await page.waitForTimeout(300); }
  if (shot.click) { await page.locator(shot.click).first().click(); await page.waitForTimeout(600); }
  if (shot.after) { await page.evaluate(shot.after); await page.waitForTimeout(300); }
  await page.evaluate(() => { const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n; while ((n = w.nextNode())) n.nodeValue = n.nodeValue.replace(/\/tmp\/tmp\.[A-Za-z0-9]+\/data\/example-computer/g, ""); });  // the example server's folder is not part of what a picture shows
  await page.screenshot({ path: `${out}/${shot.file}` });
  const wide = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  if (wide > 0) failed = true;
  console.log(shot.file, wide > 0 ? `SCROLLS SIDEWAYS by ${wide}px` : "ok");
  if (shot.upToDate) await page.unroute("**/api/releases", upToDate);
  if (shot.cleanup) await page.evaluate(shot.cleanup);
}
console.log(errors.length ? `Console errors:\n${errors.join("\n")}` : "No console errors");
await browser.close();
process.exit(failed || errors.length ? 1 : 0);
