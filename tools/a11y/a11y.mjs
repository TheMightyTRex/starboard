// Accessibility check of every page (owner, 12 November 2026: "a full accessibility check. Keyboard and screen readers
// and other assistive tools"), against the example-data server; tools/a11y.sh runs it in the Playwright image.
// The design system's ACCESSIBILITY.md is the checklist: WCAG 2.2 AA by axe-core in Light, Dark and High contrast;
// one h1, headings in order, landmarks, the skip link first, the tab title; keyboard order with visible focus and no
// trap; the Display slide-out and a dialog keep focus inside, close with Escape and give focus back; reflow at 320 px
// and at 175% text; forced colours (Windows High Contrast) keep focus visible; reduced motion stops movement; live
// regions; labels and errors tied to their fields. Prints one line per finding and a summary; writes a11y.json.
import { chromium } from "playwright";
import fs from "fs";
import { labelInName } from "./voice.mjs";

const base = process.env.BASE || "http://127.0.0.1:18796";
const password = fs.readFileSync(process.env.PASSWORD_FILE, "utf8").trim();
const AXE = fs.readFileSync(process.env.AXE || "/tmp/a/node_modules/axe-core/axe.min.js", "utf8");
const pages = (process.env.PAGES || "").split(",").filter(Boolean);
const findings = [];
// What failed, with the locator Playwright was waiting for (its second line), so a finding says where to look.
const why = (e) => e.message.split("\n").map((l) => l.trim()).filter((l) => l && !/^call log:?$/i.test(l)).slice(0, 2).join(" ");
const SENDS_ON = new Set(["login.html", "setup.html"]);
const add = (page, area, rule, detail, count = 1) => findings.push({ page, area, rule, detail: String(detail).slice(0, 300), count });

const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 1280, height: 860 }, bypassCSP: true });  // only so axe can be injected
const page = await ctx.newPage();
await page.goto(`${base}/login.html`);
await page.locator("#password").fill(password);
await page.locator("#password").press("Enter");
await page.waitForURL((u) => !u.pathname.endsWith("login.html"), { timeout: 15000 }).catch(() => {});

async function settle() {
  await page.waitForLoadState("networkidle", { timeout: 8000 }).catch(() => {});
  // Content drawn after the first answer: wait until nothing says it is busy, then a moment more.
  await page.waitForFunction(() => !document.querySelector("[aria-busy=true]"), null, { timeout: 8000 }).catch(() => {});
  await page.waitForLoadState("networkidle", { timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(900);
}

async function axe(name, mode) {
  await page.addScriptTag({ content: AXE });
  const r = await page.evaluate(async () => {
    const res = await window.axe.run(document, { runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"] },
      resultTypes: ["violations"] });
    return res.violations.map((v) => ({ id: v.id, impact: v.impact, help: v.help, nodes: v.nodes.length,
      where: v.nodes.slice(0, 3).map((n) => n.target.join(" ")).join(" | ") }));
  });
  for (const v of r) add(name, `axe ${mode}`, v.id, `${v.impact}: ${v.help} (${v.where})`, v.nodes);
}

async function structure(name) {
  const s = await page.evaluate(() => {
    const vis = (e) => !!(e.offsetParent || e.getClientRects().length);
    const hs = [...document.querySelectorAll("h1,h2,h3,h4,h5,h6")].filter(vis).map((h) => Number(h.tagName[1]));
    let skipped = null;
    for (let i = 1; i < hs.length; i++) if (hs[i] > hs[i - 1] + 1) { skipped = `h${hs[i - 1]} then h${hs[i]}`; break; }
    const focusable = [...document.querySelectorAll("a[href],button,input,select,textarea,[tabindex]")].filter((e) => e.tabIndex >= 0 && !e.disabled && vis(e));
    const unlabelled = [...document.querySelectorAll("input,select,textarea")].filter((e) => vis(e) && e.type !== "hidden" && e.type !== "file"
      && !(e.labels && e.labels.length) && !e.getAttribute("aria-label") && !e.getAttribute("aria-labelledby")).map((e) => e.id || e.name || e.outerHTML.slice(0, 60));
    const iconOnly = [...document.querySelectorAll("button,a[href]")].filter((b) => vis(b) && !b.textContent.trim() && !b.getAttribute("aria-label")
      && !b.getAttribute("aria-labelledby") && !b.getAttribute("title")).map((b) => b.outerHTML.slice(0, 80));
    const small = [...document.querySelectorAll("button,a.btn,input[type=checkbox],input[type=radio],select")].filter(vis).filter((b) => {
      const r = b.getBoundingClientRect(); return r.width > 0 && (r.width < 24 || r.height < 24);
    }).map((b) => (b.getAttribute("aria-label") || b.textContent.trim() || b.id || b.tagName).slice(0, 40));
    return { h1: hs.filter((h) => h === 1).length, skipped, header: !!document.querySelector("header, [role=banner]"),
      nav: !!document.querySelector("nav, [role=navigation]"), main: !!document.querySelector("main, [role=main]"),
      firstSkip: focusable[0]?.classList.contains("skip-link") || /skip to main/i.test(focusable[0]?.textContent || ""),
      title: document.title, live: !!document.querySelector("[aria-live], [role=status], [role=alert]"), unlabelled, iconOnly, small,
      lang: document.documentElement.lang };
  });
  if (s.h1 !== 1) add(name, "structure", "one-h1", `${s.h1} visible h1`);
  if (s.skipped) add(name, "structure", "heading-order", s.skipped);
  for (const k of ["header", "nav", "main"]) if (!s[k]) add(name, "structure", `landmark-${k}`, `no ${k}`);
  if (!s.firstSkip) add(name, "keyboard", "skip-link-first", "the first Tab stop is not Skip to main content");
  if (!/ · /.test(s.title)) add(name, "structure", "tab-title", `"${s.title}"`);
  if (!s.live) add(name, "screen reader", "live-region", "no polite live region");
  if (!/^en/.test(s.lang)) add(name, "screen reader", "lang", `lang="${s.lang}"`);
  if (s.unlabelled.length) add(name, "screen reader", "field-label", s.unlabelled.join(", "), s.unlabelled.length);
  if (s.iconOnly.length) add(name, "screen reader", "icon-button-name", s.iconOnly.join(" | "), s.iconOnly.length);
  if (s.small.length) add(name, "size", "target-24px", s.small.slice(0, 6).join(", "), s.small.length);
  await voice(name);
}

// Voice control (owner, 27 November 2026): the accessible name holds the visible words (WCAG 2.5.3). See tools/a11y/voice.mjs.
async function voice(name) {
  const names = await page.evaluate(labelInName);
  for (const m of names) console.log(`VOICE ${name} | ${m.selector} | shows "${m.visible}" | named "${m.name}"`);
  if (names.length) add(name, "voice", "label-in-name", names.slice(0, 5).map((m) => `${m.selector} shows "${m.visible}", is named "${m.name}"`).join(" | "), names.length);
}

async function keyboard(name) {
  await page.evaluate(() => { document.activeElement?.blur(); window.scrollTo(0, 0); });
  await page.mouse.click(1, 1).catch(() => {});
  const seen = [];
  let stuck = 0, invisible = [], hidden = [], covered = [];
  for (let i = 0; i < 45; i++) {
    await page.keyboard.press("Tab");
    const f = await page.evaluate(() => {
      const e = document.activeElement;
      if (!e || e === document.body) return null;
      const cs = getComputedStyle(e);
      const r = e.getBoundingClientRect();
      // The ring may be on the element, on the card around it, or on its cover (a whole-card link), or an SVG stroke.
      const shows = (n) => { const s = getComputedStyle(n); return (s.outlineStyle !== "none" && parseFloat(s.outlineWidth) >= 2) ||
        (s.boxShadow && s.boxShadow !== "none") || (n instanceof SVGElement && s.stroke !== "none" && parseFloat(s.strokeWidth) >= 2); };
      const card = e.closest(".media-card, .network-card, .collection-card, .card, .row, li");
      const near = [e, e.parentElement, e.parentElement?.parentElement, ...(card ? [card, ...card.querySelectorAll(".cover, img")] : [])].filter(Boolean);
      const ring = near.some(shows);
      const header = document.querySelector(".site-header");
      const hb = header ? header.getBoundingClientRect() : null;
      const sticky = header && getComputedStyle(header).position === "sticky";
      const top = document.elementFromPoint(Math.max(0, Math.min(innerWidth - 1, r.left + r.width / 2)), Math.max(0, Math.min(innerHeight - 1, r.top + Math.min(r.height / 2, 10))));
      const all = [...document.querySelectorAll("*")];
      return { key: (e.id || "") + "|" + e.tagName + "|" + (e.getAttribute("aria-label") || e.textContent || e.name || "").trim().slice(0, 30) + "#" + all.indexOf(e),
        ring, size: r.width * r.height, inside: e.closest("dialog,[role=dialog]") ? 1 : 0,
        covered: !!(sticky && hb && r.top < hb.bottom - 2 && r.bottom > 0 && !header.contains(e) && top && header.contains(top)) };
    });
    if (!f) continue;
    if (seen.length && seen[seen.length - 1] === f.key) { if (++stuck > 2) break; } else stuck = 0;
    seen.push(f.key);
    if (!f.ring) invisible.push(f.key);
    if (f.size === 0) hidden.push(f.key);
    if (f.covered) covered.push(f.key);
  }
  if (stuck > 2) add(name, "keyboard", "trap", `focus stays on ${seen[seen.length - 1]}`);
  if (invisible.length) add(name, "keyboard", "focus-visible", [...new Set(invisible)].slice(0, 5).join(" ; "), new Set(invisible).size);
  if (hidden.length) add(name, "keyboard", "focus-on-hidden", [...new Set(hidden)].slice(0, 5).join(" ; "), new Set(hidden).size);
  if (covered.length) add(name, "keyboard", "focus-not-obscured", [...new Set(covered)].slice(0, 5).join(" ; "), new Set(covered).size);
}

async function reflow(name) {
  await page.setViewportSize({ width: 320, height: 700 });
  await page.waitForTimeout(300);
  const over = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  if (over > 1) add(name, "reflow", "320px", `${over}px sideways scroll`);
  await page.setViewportSize({ width: 1280, height: 860 });
  await page.evaluate(() => document.documentElement.classList.add("pref-text-175"));
  await page.waitForTimeout(200);
  const over2 = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  if (over2 > 1) add(name, "reflow", "text-175", `${over2}px sideways scroll at 175% text`);
  await page.evaluate(() => document.documentElement.classList.remove("pref-text-175"));
}

const ALL = pages.length ? pages : fs.readdirSync(process.env.WEB || "/web").filter((f) => f.endsWith(".html") &&
  !["login.html", "setup.html", "offline.html", "wanted-moved.html"].includes(f))
  // A plug-in's own page with a plug-in: the example Styles plug-in, just updated, shows What is new (DASH-393).
  .concat(["settings-plugin.html?id=styles", "settings-plugin.html?id=watch-stats", "settings-plugin.html?id=notifications",
    "settings-plugin.html?id=audio-description-sources", "settings-plugin.html?id=audio-description-tracks",
    "settings-plugin.html?id=jellystat", "settings-plugin.html?id=tdarr", "settings-plugin.html?id=direct-play",
    "settings-plugin.html?id=jellyfin", "settings-plugin.html?id=picture-shrinker", "settings-plugin.html?id=on-demand", "settings-plugin.html?id=library-cleanup"]);  // built from a zip, with Jellyfin libraries, and Put back on each row (plug-in API 1.15, DASH-406)  // a PNG logo and a schedule setting (plug-in API 1.14)  // Direct play (DASH-425)  // app plug-ins (DASH-411)  // links on rows and a file-only upload (DASH-410)  // read-only tables (DASH-402), settings in sections with secrets (DASH-401)
for (const name of ALL) {
  try {
    await page.goto(`${base}/${name}`);
    await settle();
    if (new URL(page.url()).pathname !== `/${name.split("?")[0]}`) {
      // Signed in and set up, the sign-in and set-up pages send the visitor on to the dashboard, as they should: they are
      // named when a change touches them (tools/changed-pages.py), and their states have their own check below (DASH-636).
      if (!SENDS_ON.has(name)) add(name, "page", "redirects", page.url());
      continue;
    }
    await axe(name, "light");
    await structure(name);
    await keyboard(name);
    await reflow(name);
    // Each scheme is scanned as the page is first seen, as the light scan is: from the top, nothing focused. The
    // keyboard walk scrolls, and a row left partly under the sticky header measured as a small target (13 November
    // 2026: wanted-films.html, and the index.html target-size flake).
    const fromTop = () => page.evaluate(() => { document.activeElement?.blur(); window.scrollTo(0, 0); });
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await fromTop();
    await page.waitForTimeout(150);
    await axe(name, "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await fromTop();
    await page.waitForTimeout(150);
    await axe(name, "high contrast");
    console.log(`checked ${name}`);
  } catch (e) { add(name, "page", "error", why(e)); }
}

// The error page (DASH-715): a missing address, in Light, Dark and High contrast, with its one h1 and one main.
if (!pages.length || pages.some((p) => p.includes("error"))) {
  const name = "error-page (404)";
  try {
    await page.goto(`${base}/no-such-page.html`);
    await settle();
    await axe(name, "light");
    const shape = await page.evaluate(() => ({ h1: document.querySelectorAll("h1").length, main: document.querySelectorAll("main").length, lang: document.documentElement.lang, title: document.title }));
    if (shape.h1 !== 1 || shape.main !== 1 || !shape.lang || !shape.title) add(name, "structure", "error-page", JSON.stringify(shape));
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe(name, "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe(name, "high contrast");
    console.log(`checked ${name}`);
  } catch (e) { add(name, "page", "error", why(e)); }
}

// Why is this here? open on Other services (DASH-557), in Light, Dark and High contrast.
if (!pages.length || pages.some((p) => p.includes("apps-services"))) {
  try {
    await page.goto(`${base}/apps-services.html`);
    await settle();
    await page.locator("#why-here").click();
    await page.waitForFunction(() => document.querySelector("#side-panel .rows"), null, { timeout: 8000 }).catch(() => {});
    await page.waitForTimeout(500);
    const name = "apps-services.html, Why is this here?";
    await axe(name, "light");
    await structure(name);
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe(name, "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe(name, "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
    console.log("checked Why is this here?");
  } catch (e) { add("apps-services.html, Why is this here?", "page", "error", why(e)); }
}

// Catalogue sources with the Stallboard tick on, and the Stallboard tab it adds (DASH-563), in Light, Dark and High contrast.
if (!pages.length || pages.some((p) => p.includes("settings-plugins-catalogue"))) {
  const scan = async (name) => {
    await axe(name, "light");
    await structure(name);
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe(name, "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe(name, "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
  };
  try {
    await page.goto(`${base}/settings-plugins-catalogue.html`);
    await settle();
    await page.evaluate(() => api("/api/plugins/catalogues", { method: "POST", body: { action: "builtin", id: "stallboard", on: true } }));
    await page.goto(`${base}/settings-plugins-catalogue.html`);
    await settle();
    await page.getByRole("tab", { name: "Catalogue sources", exact: true }).click();
    await page.waitForTimeout(300);
    await scan("settings-plugins-catalogue.html, Catalogue sources with Stallboard on");
    await page.getByRole("tab", { name: "Stallboard", exact: true }).click();
    await page.waitForTimeout(300);
    await scan("settings-plugins-catalogue.html, the Stallboard tab");
    await page.evaluate(() => api("/api/plugins/catalogues", { method: "POST", body: { action: "builtin", id: "stallboard", on: false } }));
    console.log("checked the Stallboard catalogue");
  } catch (e) { add("settings-plugins-catalogue.html, Stallboard", "page", "error", why(e)); }
}

// A custom card (DASH-555): its panel with the chosen fields and the fields to choose from, and the dashboard with the card
// on it, in Light, Dark and High contrast.
if (!pages.length || pages.some((p) => p.includes("apps-services"))) {
  try {
    await page.goto(`${base}/apps-services.html`);
    await settle();
    await page.locator("[data-json-card]").first().click();
    await page.waitForSelector("#jc-ask", { timeout: 8000 });
    await page.locator("#jc-ask").click();
    await page.waitForSelector("#jc-filter", { timeout: 8000 }).catch(() => {});
    await page.waitForTimeout(500);
    await page.evaluate(() => window.scrollTo(0, 0));  // Playwright scrolled the page to reach the row; axe is run from the top as for the other panels
    await page.waitForTimeout(200);
    const name = "apps-services.html, custom card";
    await axe(name, "light");
    await structure(name);
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe(name, "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe(name, "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
    console.log("checked the custom card panel");
  } catch (e) { add("apps-services.html, custom card", "page", "error", why(e)); }
}
if (!pages.length || pages.some((p) => p.includes("dashboard"))) {
  try {
    await page.goto(`${base}/dashboard.html`);
    await settle();
    await page.evaluate(async () => {
      const cards = (await api("/api/json-cards")).cards;
      const cfg = await api("/api/config/general", { method: "PUT", body: { dashboard: { layout: "glance", cards: [{ id: `json:${cards[0].id}`, size: "half" }, { id: "health", size: "half" }] } } });
      dash = cfg.dashboard; draw();
    });
    await page.waitForSelector('[data-card^="json:"] dl', { timeout: 8000 });
    await page.waitForTimeout(500);
    const name = "dashboard.html, custom card";
    await axe(name, "light");
    await structure(name);
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe(name, "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe(name, "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
    await page.evaluate(async () => { await api("/api/config/general", { method: "PUT", body: { dashboard: { layout: "glance", cards: null } } }); });
    console.log("checked the custom card on the dashboard");
  } catch (e) { add("dashboard.html, custom card", "page", "error", why(e)); }
}

// System load as graphs and as text (DASH-679): both cards on the dashboard, the graphs drawn from readings a minute apart,
// in Light, Dark and High contrast.
if (!pages.length || pages.some((p) => p.includes("dashboard"))) {
  try {
    await page.goto(`${base}/dashboard.html`);
    await settle();
    await page.evaluate(async () => {
      const cfg = await api("/api/config/general", { method: "PUT", body: { dashboard: { layout: "glance", cards: [{ id: "loadgraphs", size: "small" }, { id: "load", size: "small" }, { id: "loadnetwork", size: "small" }, { id: "loaddisk", size: "small" }] } } });
      dash = cfg.dashboard;
      const now = Date.now();
      loadReadings.length = 0;
      for (let i = 8; i >= 1; i--) loadReadings.push({ t: now - i * 60000 - 1000, load: 0.4 + i / 10, mem: 40 + i });
      draw();
    });
    await page.waitForSelector('[data-card="loadgraphs"] svg.sparkline', { timeout: 8000 });
    await page.waitForSelector('[data-card="load"] dl', { timeout: 8000 });
    await page.waitForTimeout(500);
    const name = "dashboard.html, system load graphs and text";
    await axe(name, "light");
    await structure(name);
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe(name, "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe(name, "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
    await page.evaluate(async () => { await api("/api/config/general", { method: "PUT", body: { dashboard: { layout: "glance", cards: null } } }); });
    console.log("checked the system load cards on the dashboard");
  } catch (e) { add("dashboard.html, system load cards", "page", "error", why(e)); }
}

// The media server plug-in (DASH-565): Jellyfin's own plug-in page, with its Media server card and the state chip with its
// shape, and the catalogue's Media servers tab, in Light, Dark and High contrast.
if (!pages.length || pages.some((p) => p.includes("settings-plugin"))) {
  const scan = async (name) => {
    await axe(name, "light");
    await structure(name);
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe(name, "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe(name, "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
  };
  try {
    await page.goto(`${base}/settings-plugin.html?id=jellyfin`);
    await settle();
    await scan("settings-plugin.html, Jellyfin as the media server");
    await page.goto(`${base}/settings-plugins-catalogue.html`);
    await settle();
    await page.getByRole("tab", { name: "Media servers", exact: true }).click();
    await page.waitForTimeout(300);
    await scan("settings-plugins-catalogue.html, the Media servers tab");
    console.log("checked the media server plug-in");
  } catch (e) { add("settings-plugin.html, Jellyfin as the media server", "page", "error", why(e)); }
}

// Alerts, The server itself (DASH-556): the host alerts' switches, limits and times, with More settings on, in Light, Dark and High contrast.
if (!pages.length || pages.includes("settings-general-alerts.html")) {
  const name = "settings-general-alerts.html, The server itself";
  try {
    await page.goto(`${base}/settings-general-alerts.html`);
    await settle();
    await page.evaluate(() => api("/api/config/general", { method: "PUT", body: { settings_advanced: true } }));
    await page.goto(`${base}/settings-general-alerts.html`);
    await settle();
    await page.getByRole("tab", { name: "The server itself", exact: true }).click();
    await page.waitForTimeout(300);
    await axe(name, "light");
    await structure(name);
    await keyboard(name);
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe(name, "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe(name, "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
    await page.evaluate(() => api("/api/config/general", { method: "PUT", body: { settings_advanced: false } }));
    console.log("checked the host alerts");
  } catch (e) { add(name, "page", "error", why(e)); }
}

// Search with its results and More filters open (DASH-301): the filters only show once something is searched for.
if (!pages.length || pages.includes("search.html")) {
  const name = "search.html?q=harbour, More filters";
  try {
    await page.goto(`${base}/search.html?q=harbour`);
    await settle();
    await page.waitForSelector("#sf-more", { timeout: 10000 });
    if ((await page.getAttribute("#sf-more", "aria-expanded")) !== "true") await page.click("#sf-more");
    await page.waitForTimeout(1500);  // Reelix's lookups arrive
    await axe(name, "light");
    await keyboard(name);
    await reflow(name);
    await page.evaluate(() => { document.activeElement?.blur(); window.scrollTo(0, 0); document.documentElement.setAttribute("data-theme", "dark"); });
    await page.waitForTimeout(150);
    await axe(name, "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe(name, "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
    console.log(`checked ${name}`);
  } catch (e) { add(name, "page", "error", why(e)); }
}

// A plug-in update (plug-in API 1.14, DASH-424): the warning with What is new and how it is kept safe, then the
// update's steps dialog with its result, each in Light, Dark and High contrast, with its structure.
if (!pages.length || pages.some((p) => p.includes("picture-shrinker"))) {
  const scan = async (name) => {
    await axe(name, "light");
    await structure(name);
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe(name, "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe(name, "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
  };
  try {
    await page.goto(`${base}/settings-plugin.html?id=picture-shrinker`);
    await settle();
    const versions = page.getByRole("tab", { name: "Versions", exact: true });  // the topic tabs show one part at a time
    if (await versions.count()) { await versions.click(); await page.waitForTimeout(300); }
    await page.getByRole("button", { name: "Update to 1.1.0…" }).first().click();
    const warn = page.getByRole("dialog", { name: "Update Picture shrinker to 1.1.0?" });
    await warn.waitFor({ timeout: 8000 });
    await page.waitForTimeout(400);
    await scan("settings-plugin.html?id=picture-shrinker, Update warning");
    await page.locator("#pl-install-password").fill(password);
    await warn.getByRole("button", { name: "Update Picture shrinker", exact: true }).click();
    const run = page.getByRole("dialog", { name: "Updating Picture shrinker to 1.1.0" });
    await run.locator(".notice__title").waitFor({ timeout: 20000 });
    await scan("settings-plugin.html?id=picture-shrinker, Update steps");
    await run.getByRole("button", { name: "Done" }).click();
    await settle();
    await scan("settings-plugin.html?id=picture-shrinker, What is new after the update");
    console.log("checked the plug-in update");
  } catch (e) { add("settings-plugin.html?id=picture-shrinker, Update", "page", "error", why(e)); }
}

// Check for updates and What is new (DASH-462): Ready to update after a check, and the What is new slide-out with
// every waiting update's notes, in Light, Dark and High contrast, with its structure.
if (!pages.length || pages.some((p) => p.includes("settings-updates"))) {
  const scan = async (name) => {
    await axe(name, "light");
    await structure(name);
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe(name, "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe(name, "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
  };
  try {
    await page.goto(`${base}/settings-updates.html`);
    await settle();
    await page.locator("#check-updates-now").click();
    await page.locator("#up-list-summary", { hasText: "Last checked at" }).waitFor({ timeout: 30000 });
    await scan("settings-updates.html, after Check for updates");
    await page.locator("#whats-new").click();
    await page.locator("#side-panel section.release-notes").first().waitFor({ timeout: 15000 });
    await page.waitForTimeout(300);
    await scan("settings-updates.html, What is new");
    await page.keyboard.press("Escape");
    // About (DASH-408): the accessibility and lean sections, in a tab that is hidden until it is chosen.
    await page.goto(`${base}/settings-about.html`);  // About is its own page since DASH-780
    await settle();
    await scan("settings-about.html, About");
    console.log("checked Check for updates, What is new and About");
  } catch (e) { add("settings-updates.html, What is new", "page", "error", why(e)); }
}

// A download that needs attention (DASH-496): its slide-out with what is wrong, the actions and the folder, and the
// question before deleting, in Light, Dark and High contrast, with its structure. Nothing is deleted.
if (!pages.length || pages.some((p) => p.startsWith("downloads.html"))) {
  const scan = async (name) => {
    await axe(name, "light");
    await structure(name);
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe(name, "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe(name, "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
  };
  try {
    await page.goto(`${base}/downloads.html`);
    await settle();
    await page.locator("#queue button", { hasText: "Sample Science Weekly" }).click();
    await page.locator("#attention .action-list").first().waitFor({ timeout: 15000 });
    await page.waitForTimeout(300);
    await scan("downloads.html, a download that needs attention");
    await page.locator("#attention [data-action=delete]").click();
    await page.locator("dialog[open]").waitFor({ timeout: 5000 });
    await page.waitForTimeout(300);
    await scan("downloads.html, before deleting a download's files");
    await page.keyboard.press("Escape");
    await page.keyboard.press("Escape");
    console.log("checked a download that needs attention");
  } catch (e) { add("downloads.html, a download that needs attention", "page", "error", why(e)); }
}

// Restart where it is needed (DASH-470): Restart Jellyfin on System, Overview, Settings, Updates and Settings, Apps,
// Jellyfin, while Jellyfin says Restart needed (made up with page routes), and while it works, in Light, Dark and
// High contrast, with its structure. Nothing is restarted: the restart itself is a made-up answer that never ends.
// Plug-in updates (owner, 26 November 2026): the list, after Check for updates now, and What is new.
if (!pages.length || pages.some((p) => p.includes("settings-updates-plugins") || p.includes("settings-plugins"))) {
  const scanP = async (name) => {
    await axe(name, "light");
    await structure(name);
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe(name, "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe(name, "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
  };
  try {
    for (const name of ["settings-updates.html#up-plugins", "settings-plugins.html"]) {
      await page.goto(`${base}/${name}`);
      await settle();
      await page.locator("#plu-check").click();
      await page.locator("#plu-check-result", { hasText: /Read \d+ catalogue|Try again in/ }).waitFor({ timeout: 30000 });
      await scanP(`${name}, after Check for updates now`);
    }
    await page.locator("#plugin-updates button", { hasText: "What is new" }).first().click();
    await page.locator("#side-panel").waitFor({ timeout: 15000 });
    await page.waitForTimeout(800);
    await scanP("settings-plugins.html, What is new in a plug-in");
    await page.keyboard.press("Escape");
    console.log("checked the plug-in update list");
  } catch (e) { add("settings-updates.html#up-plugins", "page", "error", why(e)); }
}

if (!pages.length || pages.some((p) => /^system\.html|settings-updates|settings-jellyfin/.test(p))) {
  const scan = async (name) => {
    await axe(name, "light");
    await structure(name);
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe(name, "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe(name, "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
  };
  const needed = (extra) => async (route) => {
    if (route.request().method() !== "GET") return route.continue();
    const b = await (await route.fetch()).json().catch(() => ({}));
    await route.fulfill({ contentType: "application/json", body: JSON.stringify({ ...b, ...extra(b), restart: true, can_restart: true }) });
  };
  const overview = needed((b) => ({ configured: true, name: "Jellyfin", version: b.version || "10.11.2", playing: b.playing || [], added: b.added || [] }));
  const updates = needed((b) => ({ connected: true, count: b.count || 1 }));
  const plugins = needed(() => ({}));
  const away = (route) => route.request().method() === "POST" ? route.fulfill({ contentType: "application/json", body: "{}" })
    : route.fulfill({ contentType: "application/json", body: JSON.stringify({ answering: false, restart: null }) });
  try {
    await page.route(/\/api\/jellyfin(\?fresh=1)?$/, overview);
    await page.route(/\/api\/updates\/jellyfin$/, updates);
    await page.route(/\/api\/jellyfin\/plugins$/, plugins);
    await page.route(/\/api\/jellyfin\/restart$/, away);
    await page.goto(`${base}/system.html`);
    await settle();
    await scan("system.html, Restart Jellyfin");
    await page.locator("#jellyfin-panel [data-restart] button").click();
    await page.getByRole("dialog").getByRole("button", { name: "Restart Jellyfin", exact: true }).click();
    await page.waitForTimeout(500);
    await scan("system.html, Restart Jellyfin while it works");
    await page.goto(`${base}/settings-updates.html`);
    await settle();
    await page.locator("[data-key=jellyfin-plugins] [data-restart]").waitFor({ timeout: 10000 });
    await scan("settings-updates.html, Restart Jellyfin");
    await page.goto(`${base}/settings-jellyfin.html`);
    await settle();
    await scan("settings-jellyfin.html, Restart Jellyfin");
    console.log("checked Restart where it is needed");
  } catch (e) { add("Restart where it is needed", "page", "error", why(e)); }
  await page.unroute(/\/api\/jellyfin(\?fresh=1)?$/, overview);
  await page.unroute(/\/api\/updates\/jellyfin$/, updates);
  await page.unroute(/\/api\/jellyfin\/plugins$/, plugins);
  await page.unroute(/\/api\/jellyfin\/restart$/, away);
}

// Administration on the media server tab (#299): People, video conversion, devices, network, API keys, name and backups, each read
// (made-up answers through page routes, nothing is asked of a server), one person ticked so the selection bar shows, in Light, Dark and High contrast.
if (!pages.length || pages.some((p) => p.includes("settings-jellyfin"))) {
  const answers = {
    people: { rows: [{ id: "e".repeat(32), name: "Sam", admin: true, paused: false, hidden: false, seen: "2026-12-10T09:00:00Z" }, { id: "u2", name: "Alex", admin: false, paused: true, hidden: true, seen: "" }] },
    playing: { rows: [{ id: "s1", user: "Alex", title: "Harbour: Pilot", device: "Lounge TV", app: "Jellyfin Android TV", paused: false, progress: 25, converting: true }] },
    libraries: { rows: [{ id: "lib1", name: "Films", type: "movies", folders: ["/data/media/movies"], count: 120 }] },
    tasks: { rows: [{ id: "t1", name: "Scan media library", group: "Library", state: "idle", when: "every day at 03:30", last: "Completed 2026-12-10 03:31" }] },
    devices: { rows: [{ id: "d1", name: "Lounge TV", app: "Jellyfin Android TV", version: "0.18", user: "Sam", seen: "2026-12-10T09:00:00Z" }] },
    keys: { rows: [{ id: "a1b2c3d4e5f6", app: "Starboard", made: "2026-11-01T00:00:00Z", own: true }, { id: "f6e5d4c3b2a1", app: "Old script", made: "2026-10-01T00:00:00Z", own: false }] },
    backups: { rows: [{ id: "one.zip", name: "one.zip", made: "2026-12-08T00:00:00Z", what: "Server 10.11.1" }] },
    version: { app: "jellyfin", name: "Jellyfin", version: "10.11.4", latest: "10.11.5", update: true, said: "Version 10.11.5 is ready. You have 10.11.4" },
  };
  const admin = {
    playback: { rows: [{ key: "hardware", label: "Hardware that converts video", hint: "Choose the one that matches the chip.", kind: "choice", choices: [["none", "None, use the processor"], ["vaapi", "VAAPI"]], value: "none", confirm: false },
      { key: "tone_mapping", label: "Tone mapping for HDR video", hint: "Makes HDR video look right.", kind: "switch", choices: [], value: false, confirm: false }] },
    network: { rows: [{ key: "remote", label: "Allow remote access", hint: "Off stops every connection from outside.", kind: "switch", choices: [], value: true, confirm: true },
      { key: "http_port", label: "Port", hint: "Change it in the server's own page.", kind: "fact", choices: [], value: "8096", confirm: false }] },
    branding: { rows: [{ key: "name", label: "Server name", hint: "Shown when people choose a server.", kind: "text", choices: [], value: "Harbour", confirm: false }] },
  };
  const ideas = [["playing", "Now playing", [["stop", "confirm"]]], ["people", "People", [["pause", "confirm"], ["resume", "none"], ["admin", "confirm"], ["not_admin", "confirm"], ["remove", "password"], ["access", "confirm", true]]],
    ["libraries", "Libraries", [["scan", "none"], ["refresh", "confirm"], ["add", "confirm", true], ["edit", "confirm", true], ["remove", "password"]]], ["tasks", "Scheduled tasks", [["run", "none"], ["schedule", "none", true]]], ["backups", "Backups", [["make", "none"]]],
    ["devices", "Devices", [["sign_out", "confirm"]]], ["keys", "API keys", [["revoke", "password"]]]]
    .map(([id, title, acts]) => ({ id, title, actions: acts.map(([a, risk, form]) => ({ id: a, risk, form: !!form })) }));
  const fixed = (body) => (route) => route.request().method() === "GET" ? route.fulfill({ contentType: "application/json", body: JSON.stringify(body) }) : route.continue();
  const shared = fixed({ app: "jellyfin", name: "Jellyfin", ready: true, why: "", page: "/web/#/dashboard", ideas });
  const overviewAdmin = async (route) => {
    const b = await (await route.fetch()).json().catch(() => ({}));
    await route.fulfill({ contentType: "application/json", body: JSON.stringify({ ...b, active: "jellyfin", name: "Jellyfin", parts: ["playback", "network", "branding"], coverage: b.coverage || [], address: b.address || "" }) });
  };
  try {
    await page.route(/\/api\/media-server\/admin$/, overviewAdmin);
    await page.route(/\/api\/shared\/jellyfin$/, shared);
    for (const part of Object.keys(admin)) await page.route(new RegExp(`/api/media-server/admin/${part}$`), fixed(admin[part]));
    for (const part of Object.keys(answers)) await page.route(new RegExp(`/api/shared/jellyfin/${part}$`), fixed(answers[part]));
    await page.goto(`${base}/settings-jellyfin.html`);
    await settle();
    await page.getByRole("tab", { name: "Administration" }).click().catch(() => {});
    for (const label of ["Read what is playing", "Read the people", "Read the libraries", "Read the scheduled tasks", "Read the backups", "Read the devices", "Read the API keys",
      "Read the video conversion settings", "Read the network settings", "Read the name and message"]) {
      await page.getByRole("button", { name: label }).click();
      await page.waitForTimeout(400);
    }
    await page.getByLabel("Choose Sam").check();
    await page.waitForTimeout(200);
    await axe("settings-jellyfin.html, Administration read", "light");
    await structure("settings-jellyfin.html, Administration read");
    // A whole list is never a live region, or each redraw reads it all out (DASH-887).
    const liveLists = await page.evaluate(() => [...document.querySelectorAll("[aria-live],[role=status],[role=log]")].filter((e) => e.querySelector("table")).map((e) => e.id || e.className));
    if (liveLists.length) add("settings-jellyfin.html, Administration read", "screen reader", "whole-list-live", liveLists.join(", "), liveLists.length);
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe("settings-jellyfin.html, Administration read", "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe("settings-jellyfin.html, Administration read", "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
    // A change with a form (DASH-860): the slide-out with the shared settings form, from the made-up Jellyfin's libraries.
    await page.getByRole("button", { name: "Add a library" }).click();
    await page.getByRole("dialog", { name: "Add a library" }).getByLabel("Name").waitFor();
    await axe("settings-jellyfin.html, Add a library", "light");
    await structure("settings-jellyfin.html, Add a library");
    await page.keyboard.press("Escape");
    await page.waitForTimeout(300);
    for (const [button, title] of [["Change access", "Access for Sam"], ["Change when Scan media library", "When Scan media library runs"]]) {
      await page.getByRole("button", { name: button, exact: true }).click();
      await page.getByRole("dialog", { name: title }).getByRole("button", { name: "Save changes" }).waitFor();
      await axe(`settings-jellyfin.html, ${title}`, "light");
      await structure(`settings-jellyfin.html, ${title}`);
      await page.keyboard.press("Escape");
      await page.waitForTimeout(300);
    }
    console.log("checked Administration on the media server tab");
  } catch (e) { add("settings-jellyfin.html, Administration read", "page", "error", why(e)); }
  await page.unroute(/\/api\/shared\/jellyfin$/, shared);
  await page.unroute(/\/api\/media-server\/admin$/, overviewAdmin);
}

// A download app's own page (DASH-861): qBittorrent's settings in the shared settings form, each section tab, its
// categories read, and the Add a category slide-out, from the example server's made-up qBittorrent.
if (!pages.length || pages.some((p) => p.includes("settings-downloads-qbittorrent"))) {
  try {
    await page.goto(`${base}/settings-downloads-qbittorrent.html`);
    await settle();
    for (const tab of ["Folders", "Queueing", "Seeding limits"]) {
      await page.getByRole("tab", { name: tab }).click();
      await page.waitForTimeout(300);
      await axe(`settings-downloads-qbittorrent.html, ${tab}`, "light");
    }
    await page.getByRole("tab", { name: "Administration" }).click();
    await page.getByRole("button", { name: "Read the categories" }).click();
    await page.getByRole("button", { name: "Add a category" }).waitFor();
    await axe("settings-downloads-qbittorrent.html, Categories", "light");
    await structure("settings-downloads-qbittorrent.html, Categories");
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe("settings-downloads-qbittorrent.html, Categories", "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe("settings-downloads-qbittorrent.html, Categories", "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
    await page.getByRole("button", { name: "Add a category" }).click();
    await page.getByRole("dialog", { name: "Add a category" }).getByLabel("Name").waitFor();
    await axe("settings-downloads-qbittorrent.html, Add a category", "light");
    await structure("settings-downloads-qbittorrent.html, Add a category");
    await page.keyboard.press("Escape");
    await page.waitForTimeout(300);
    console.log("checked qBittorrent's page");
  } catch (e) { add("settings-downloads-qbittorrent.html", "page", "error", why(e)); }
}

// Bazarr's tasks (DASH-890): its own page with the shared Scheduled tasks part, from the example server's made-up Bazarr,
// read and in three themes; Run now on one row, said in the part's status region.
if (!pages.length || pages.some((p) => p.includes("settings-bazarr"))) {
  try {
    await page.goto(`${base}/settings-bazarr.html`);
    await settle();
    await page.getByRole("tab", { name: "Administration" }).click().catch(() => {});
    await page.getByRole("button", { name: "Read the scheduled tasks" }).click();
    await page.getByRole("button", { name: /^Run now Search for Missing Movies Subtitles/ }).waitFor();
    await axe("settings-bazarr.html, Scheduled tasks", "light");
    await structure("settings-bazarr.html, Scheduled tasks");
    const liveLists = await page.evaluate(() => [...document.querySelectorAll("[aria-live],[role=status],[role=log]")].filter((e) => e.querySelector("table")).map((e) => e.id || e.className));
    if (liveLists.length) add("settings-bazarr.html, Scheduled tasks", "screen reader", "whole-list-live", liveLists.join(", "), liveLists.length);
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe("settings-bazarr.html, Scheduled tasks", "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe("settings-bazarr.html, Scheduled tasks", "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
    console.log("checked Bazarr's tasks");
  } catch (e) { add("settings-bazarr.html", "page", "error", why(e)); }
}

// Start and stop the VPN (DASH-861): the block on Settings, Downloads, VPN, and its Stop the VPN confirmation, from the
// example server's made-up Gluetun. Cancelled, so nothing changes.
if (!pages.length || pages.some((p) => p.includes("settings-downloads"))) {
  try {
    await page.goto(`${base}/settings-downloads.html`);
    await settle();
    await page.locator("#dl-vpn-run:not([hidden])").waitFor();
    await axe("settings-downloads.html, Start and stop", "light");
    await page.locator("#dl-vpn-run").click();
    await page.getByRole("dialog", { name: "Stop the VPN?" }).waitFor();
    await axe("settings-downloads.html, Stop the VPN?", "light");
    await structure("settings-downloads.html, Stop the VPN?");
    await page.keyboard.press("Escape");
    await page.waitForTimeout(300);
    console.log("checked Start and stop");
  } catch (e) { add("settings-downloads.html, Start and stop", "page", "error", why(e)); }
}

// Usenet (DASH-861): the made-up NZBGet's folders, news servers and categories, and the Add a news server slide-out.
if (!pages.length || pages.some((p) => p.includes("settings-downloads-usenet"))) {
  try {
    await page.goto(`${base}/settings-downloads-usenet.html`);
    await settle();
    await page.getByRole("button", { name: "Read the news servers" }).click();
    await page.getByRole("button", { name: "Read the categories" }).click();
    await page.getByRole("button", { name: "Add a news server" }).waitFor();
    await axe("settings-downloads-usenet.html, News servers", "light");
    await structure("settings-downloads-usenet.html, News servers");
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe("settings-downloads-usenet.html, News servers", "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe("settings-downloads-usenet.html, News servers", "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
    await page.getByRole("button", { name: "Add a news server" }).click();
    await page.getByRole("dialog", { name: "Add a news server" }).getByLabel("Server address").waitFor();
    await axe("settings-downloads-usenet.html, Add a news server", "light");
    await structure("settings-downloads-usenet.html, Add a news server");
    await page.keyboard.press("Escape");
    await page.waitForTimeout(300);
    console.log("checked Usenet's page");
  } catch (e) { add("settings-downloads-usenet.html", "page", "error", why(e)); }
}

// Audiobookshelf on the shared pages (DASH-863): libraries, scheduled tasks and backups read from the example server's
// made-up Audiobookshelf (tests/abs_stand_in.py), in Light, Dark and High contrast; then the three slide-outs with the shared
// settings form: Add a library, Change a library and When Make a backup runs.
if (!pages.length || pages.some((p) => p.includes("settings-audiobookshelf"))) {
  try {
    await page.goto(`${base}/settings-audiobookshelf.html`);
    await settle();
    for (const label of ["Read the libraries", "Read the scheduled tasks", "Read the backups"]) {
      await page.getByRole("button", { name: label }).click();
      await page.waitForTimeout(400);
    }
    await axe("settings-audiobookshelf.html, Administration read", "light");
    await structure("settings-audiobookshelf.html, Administration read");
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe("settings-audiobookshelf.html, Administration read", "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe("settings-audiobookshelf.html, Administration read", "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
    for (const [button, title] of [["Add a library", "Add a library"], ["Change Audiobooks", "Change Audiobooks"], ["Change when Make a backup", "When Make a backup runs"]]) {
      await page.getByRole("button", { name: button, exact: true }).click();
      await page.getByRole("dialog", { name: title }).getByRole("button", { name: "Save changes" }).waitFor();
      await axe(`settings-audiobookshelf.html, ${title}`, "light");
      await structure(`settings-audiobookshelf.html, ${title}`);
      await page.keyboard.press("Escape");
      await page.waitForTimeout(300);
    }
    console.log("checked Administration on the Audiobookshelf tab");
  } catch (e) { add("settings-audiobookshelf.html, Administration read", "page", "error", why(e)); }
}

// Tdarr and Dispatcharr on the shared pages (DASH-864): the example server has neither app's adapter answers, so the
// shared pages answer with made-up rows (page routes; nothing is asked of a Tdarr or a Dispatcharr). Read every part, in
// Light, Dark and High contrast, then Pause on Tdarr's queue (focus back on its row) and When Back up Dispatcharr runs.
for (const [app, file, reads] of [["tdarr", "settings-tdarr.html", ["Read the libraries", "Read the scheduled tasks"]],
  ["dispatcharr", "settings-dispatcharr.html", ["Read the scheduled tasks", "Read the backups"]]]) {
  if (pages.length && !pages.some((p) => p.includes(file))) continue;
  let paused = false;
  const made = { tdarr: { "": { app: "tdarr", name: "Tdarr", ready: true, why: "", page: "", ideas: [
      { id: "libraries", title: "Libraries", actions: [{ id: "scan", risk: "none" }] },
      { id: "tasks", title: "Scheduled tasks", actions: [{ id: "run", risk: "none" }, { id: "pause", risk: "none" }, { id: "resume", risk: "none" }] }] },
    "/version": { app: "tdarr", name: "Tdarr", version: "3.08.00", latest: "", update: null, said: "Not checked for updates yet" },
    "/libraries": { rows: [{ id: "sb-films", name: "Films", type: "movies", folders: ["/media/movies"], count: null }, { id: "sb-series", name: "Series", type: "tvshows", folders: ["/media/tv"], count: null }] },
    "/tasks": () => ({ rows: [{ id: "work", name: "Convert and check files", group: "Queue", state: paused ? "paused" : "running", when: "In the hours chosen above", last: "", can: [paused ? "resume" : "pause"] },
      { id: "requeue", name: "Try failed files again", group: "Queue", state: "idle", when: "2 failed, only when you run it", last: "", can: ["run"] }] }),
    "/tasks/pause": () => { paused = true; return { said: "Tdarr: 1 task paused. Convert and check files: running before, paused now", changed: 1, skipped: [], changes: [] }; } },
  dispatcharr: { "": { app: "dispatcharr", name: "Dispatcharr", ready: true, why: "", page: "", ideas: [
      { id: "tasks", title: "Scheduled tasks", actions: [{ id: "run", risk: "none" }, { id: "schedule", risk: "none", form: true }] },
      { id: "backups", title: "Backups", actions: [{ id: "make", risk: "none" }] }] },
    "/version": { app: "dispatcharr", name: "Dispatcharr", version: "0.13.0", latest: "", update: null, said: "Not checked for updates yet" },
    "/tasks": { rows: [{ id: "backup", name: "Back up Dispatcharr", group: "Backups", state: "idle", when: "Every day at 03:00, keeps 3", last: "2026-12-22 03:00" }] },
    "/backups": { rows: [{ id: "dispatcharr-backup-2026.12.22.03.00.00.zip", name: "dispatcharr-backup-2026.12.22.03.00.00.zip", made: "2026-12-22T03:00:01+00:00", what: "48 KB" }] },
    "/tasks/schedule/form": { values: { how: "time", day: "every", at: "03:00", keep: 3 }, about: {}, schema: { schema: 1, id: "dispatcharr.tasks.schedule", title: "When Back up Dispatcharr runs",
      groups: [{ id: "when", title: "When it runs", fields: [{ key: "how", kind: "choice", label: "Runs", required: true, choices: [{ value: "time", label: "At a set time" }, { value: "manual", label: "Only when you run it" }] },
        { key: "at", kind: "time", label: "Time", show_if: { key: "how", value: "time" } }, { key: "keep", kind: "number", label: "Backups to keep", min: 1, max: 50, unit: "backups" }] }] } } } }[app];
  const re = new RegExp(`/api/shared/${app}`);
  const shared = (route) => {
    const tail = new URL(route.request().url()).pathname.replace(re, "");
    const got = typeof made[tail] === "function" ? made[tail]() : made[tail];
    return got ? route.fulfill({ contentType: "application/json", body: JSON.stringify(got) }) : route.continue();
  };
  try {
    await page.route(re, shared);
    await page.goto(`${base}/${file}`);
    await settle();
    for (const label of reads) {
      await page.getByRole("button", { name: label }).click();
      await page.waitForTimeout(400);
    }
    await axe(`${file}, Administration read`, "light");
    await structure(`${file}, Administration read`);
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe(`${file}, Administration read`, "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe(`${file}, Administration read`, "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
    if (app === "tdarr") {
      await page.getByRole("button", { name: "Pause Convert and check files" }).click();
      await page.getByRole("button", { name: "Resume Convert and check files" }).waitFor();
      const focus = await page.evaluate(() => document.activeElement?.textContent?.trim());
      if (focus !== "Resume Convert and check files") add(`${file}, Pause`, "focus", "error", `focus went to "${focus}", not the row's Resume`);
      const live = await page.locator('[role="status"][aria-live="polite"]').filter({ hasText: "paused now" }).count();
      if (!live) add(`${file}, Pause`, "live region", "error", "the result was not said in a polite status");
    } else {
      await page.getByRole("button", { name: "Change when Back up Dispatcharr", exact: true }).click();
      await page.getByRole("dialog", { name: "When Back up Dispatcharr runs" }).getByRole("button", { name: "Save changes" }).waitFor();
      await axe(`${file}, When Back up Dispatcharr runs`, "light");
      await structure(`${file}, When Back up Dispatcharr runs`);
      await page.keyboard.press("Escape");
      await page.waitForTimeout(300);
      const focus = await page.evaluate(() => document.activeElement?.textContent?.trim());
      if (focus !== "Change when Back up Dispatcharr") add(`${file}, When Back up Dispatcharr runs`, "focus", "error", `after Escape focus was on "${focus}"`);
    }
    console.log(`checked Administration on the ${app} page`);
  } catch (e) { add(`${file}, Administration read`, "page", "error", why(e)); }
  await page.unroute(re, shared);
}

// Settings, Apps, Kapowarr (DASH-863): the Comic Vine key and the download app on the shared settings form, from a
// made-up answer (page routes: nothing is asked of a Kapowarr), with the switch unavailable and its reason, in Light,
// Dark and High contrast.
if (!pages.length || pages.some((p) => p.includes("settings-kapowarr"))) {
  const page1 = { schema: { schema: 1, id: "kapowarr.comics", title: "Comics", app: "Kapowarr", about: "What Kapowarr needs.", gate: "none", groups: [
    { id: "comicvine", title: "Comic Vine", about: "Kapowarr finds comics through Comic Vine.", save: "group", gate: "password",
      fields: [{ key: "comicvine_key", kind: "secret", label: "Comic Vine API key", hint: "Kapowarr checks it with Comic Vine.", max_length: 100, gate: "password" }] },
    { id: "downloads", title: "Download app", about: "Kapowarr can send torrents to qBittorrent.", save: "now", gate: "none",
      fields: [{ key: "qbittorrent", kind: "switch", label: "Send torrents to qBittorrent", hint: "Starboard gives Kapowarr the qBittorrent it installed.", gate: "none" }] }] },
    values: { comicvine_key: { set: false }, qbittorrent: false },
    about: { qbittorrent: { unavailable: { reason: "Starboard did not install qBittorrent, so Kapowarr cannot be given it here" } } } };
  const fixedJson = (body) => (route) => route.fulfill({ contentType: "application/json", body: JSON.stringify(body) });
  const open = fixedJson(page1);
  const version = fixedJson({ app: "kapowarr", name: "Kapowarr", version: "1.3.2", latest: "", update: false, said: "Up to date when last checked" });
  try {
    await page.route(/\/api\/settings\/kapowarr\/comics\/open$/, open);
    await page.route(/\/api\/shared\/kapowarr\/version$/, version);
    await page.goto(`${base}/settings-kapowarr.html`);
    await settle();
    await page.locator("#kp-comics-form").waitFor();
    await axe("settings-kapowarr.html", "light");
    await structure("settings-kapowarr.html");
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe("settings-kapowarr.html", "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe("settings-kapowarr.html", "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
    console.log("checked Settings, Apps, Kapowarr");
  } catch (e) { add("settings-kapowarr.html", "page", "error", why(e)); }
  await page.unroute(/\/api\/settings\/kapowarr\/comics\/open$/, open);
  await page.unroute(/\/api\/shared\/kapowarr\/version$/, version);
}

// Kavita's shared parts on its plug-in page (DASH-863): the example server has no Kavita, so the plug-in list gains one
// (a copy of Jellystat's entry, named Kavita) and the shared pages answer with made-up libraries and tasks (page routes,
// nothing is asked of a Kavita). Read both, in Light, Dark and High contrast, then the Add a library slide-out.
if (!pages.length || pages.some((p) => p.includes("settings-plugin"))) {
  const list = async (route) => {
    const b = await (await route.fetch()).json().catch(() => ({}));
    const one = (b.plugins || []).find((x) => x.id === "jellystat");
    if (one) b.plugins.push({ ...one, id: "kavita", name: "Kavita", state: "enabled" });
    await route.fulfill({ contentType: "application/json", body: JSON.stringify(b) });
  };
  const kv = { "": { app: "kavita", name: "Kavita", ready: true, why: "", page: "", ideas: [
      { id: "libraries", title: "Libraries", actions: [{ id: "scan", risk: "none" }, { id: "add", risk: "confirm", form: true }, { id: "edit", risk: "confirm", form: true }, { id: "remove", risk: "password" }] },
      { id: "tasks", title: "Scheduled tasks", actions: [{ id: "run", risk: "none" }, { id: "schedule", risk: "none", form: true }] }] },
    "/version": { app: "kavita", name: "Kavita", version: "0.9.1.4", latest: "", update: null, said: "Not checked for updates yet" },
    "/libraries": { rows: [{ id: "2", name: "Manga", type: "manga", folders: ["/media/books/manga"], count: null }] },
    "/tasks": { rows: [{ id: "scan", name: "Scan every library", group: "Kept by itself", state: "idle", when: "Every day", last: "" }] } };
  const shared = (route) => {
    const tail = new URL(route.request().url()).pathname.replace(/^\/api\/shared\/kavita/, "");
    if (tail === "/libraries/add/form") return route.fulfill({ contentType: "application/json", body: JSON.stringify({ values: { kind: "0" }, about: {}, schema: { schema: 1, id: "kavita.libraries.add", title: "Add a library", gate: "none",
      groups: [{ id: "library", title: "The new library", save: "group", gate: "none", fields: [{ key: "name", kind: "text", label: "Name", required: true, gate: "none" },
        { key: "folder", kind: "folder", label: "Folder", required: true, gate: "none" }] }] } }) });
    return kv[tail] ? route.fulfill({ contentType: "application/json", body: JSON.stringify(kv[tail]) }) : route.continue();
  };
  try {
    await page.route(/\/api\/plugins$/, list);
    await page.route(/\/api\/shared\/kavita/, shared);
    await page.goto(`${base}/settings-plugin.html?id=kavita`);
    await settle();
    await page.getByRole("tab", { name: "Administration" }).click().catch(() => {});  // the section may be in its own topic tab
    await page.getByRole("button", { name: "Read the libraries" }).waitFor();
    await page.getByRole("button", { name: "Read the libraries" }).click();
    await page.getByRole("button", { name: "Read the scheduled tasks" }).click();
    await page.waitForTimeout(500);
    // The click scrolls the page 130px, which leaves the breadcrumbs half under the sticky header and its Settings tabs,
    // so axe measured a covered crumb (DASH-782). Read the page from the top, as every other page is read.
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.waitForTimeout(150);
    await axe("settings-plugin.html?id=kavita, shared parts", "light");
    await structure("settings-plugin.html?id=kavita, shared parts");
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe("settings-plugin.html?id=kavita, shared parts", "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe("settings-plugin.html?id=kavita, shared parts", "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
    await page.getByRole("button", { name: "Add a library" }).click();
    await page.getByRole("dialog", { name: "Add a library" }).getByRole("button", { name: "Save changes" }).waitFor();
    await axe("settings-plugin.html?id=kavita, Add a library", "light");
    await structure("settings-plugin.html?id=kavita, Add a library");
    await page.keyboard.press("Escape");
    console.log("checked Kavita's shared parts");
  } catch (e) { add("settings-plugin.html?id=kavita", "page", "error", why(e)); }
  await page.unroute(/\/api\/plugins$/, list);
  await page.unroute(/\/api\/shared\/kavita/, shared);
}
// Wizarr and Seerr on their plug-in pages (DASH-864): the plug-in list gains both (copies of Jellystat's entry) and the
// shared pages answer with made-up rows (page routes; nothing is asked of a Wizarr or a Seerr). Read every part in Light,
// Dark and High contrast, then Make an invitation and Gotify's Change slide-outs, with focus back on their buttons.
for (const app of ["wizarr", "seerr"]) {
  if (pages.length && !pages.some((p) => p.includes("settings-plugin"))) break;
  const Name = app === "wizarr" ? "Wizarr" : "Seerr";
  const list = async (route) => {
    const b = await (await route.fetch()).json().catch(() => ({}));
    const one = (b.plugins || []).find((x) => x.id === "jellystat");
    if (one) b.plugins.push({ ...one, id: app, name: Name, state: "enabled" });
    await route.fulfill({ contentType: "application/json", body: JSON.stringify(b) });
  };
  const made = app === "wizarr" ? { "": { app, name: Name, ready: true, why: "", page: "", ideas: [
      { id: "people", title: "People", actions: [{ id: "remove", risk: "password" }, { id: "access", risk: "confirm", form: true }] },
      { id: "invitations", title: "Invitations", actions: [{ id: "add", risk: "none", form: true }, { id: "remove", risk: "confirm" }] }] },
    "/people": { rows: [{ id: "2", name: "anna", admin: false, paused: false, hidden: false, seen: null, expires: "2027-03-31" }, { id: "3", name: "ben", admin: false, paused: false, hidden: false, seen: null, expires: "" }] },
    "/invitations": { rows: [{ id: "1", name: "5LKVRK1PQX", state: "pending", expires: "2026-12-30T03:43:09", used_by: "", lasts: "30 days" }] },
    "/invitations/add/form": { values: { days: "7", uses: "one", lasts: "unlimited", libraries: [] }, about: {}, schema: { schema: 1, id: "wizarr.invitations.add", title: "Make an invitation",
      groups: [{ id: "invitation", title: "The invitation", fields: [{ key: "days", kind: "choice", label: "The link works for", required: true, choices: [{ value: "1", label: "1 day" }, { value: "7", label: "7 days" }] },
        { key: "uses", kind: "choice", label: "Who can use it", required: true, choices: [{ value: "one", label: "One person" }, { value: "many", label: "Anyone with the link, until it ends" }] },
        { key: "libraries", kind: "choices", label: "Libraries they can use", choices: [{ value: "1", label: "Films (Jellyfin)" }] }] }] } } }
    : { "": { app, name: Name, ready: true, why: "", page: "", ideas: [
      { id: "people", title: "People", actions: [{ id: "remove", risk: "password" }, { id: "access", risk: "confirm", form: true }, { id: "add", risk: "confirm", form: true }] },
      { id: "tasks", title: "Scheduled tasks", actions: [{ id: "run", risk: "none" }, { id: "schedule", risk: "none", form: true }] },
      { id: "notifications", title: "Notifications", actions: [{ id: "edit", risk: "password", form: true }, { id: "test", risk: "none" }] }] },
    "/people": { rows: [{ id: "1", name: "a5admin", admin: true, paused: false, hidden: false, seen: "2026-12-23T03:23:03.000Z" }, { id: "2", name: "anna", admin: false, paused: false, hidden: false, seen: null }] },
    "/tasks": { rows: [{ id: "jellyfin-full-scan", name: "Jellyfin Full Library Scan", group: "Seerr's jobs", state: "idle", when: "Every day at 03:00", last: "" }] },
    "/notifications": { rows: [{ id: "discord", name: "Discord", on: false, ready: false }, { id: "gotify", name: "Gotify", on: true, ready: true }] },
    "/notifications/edit/form": { values: { on: true, url: "http://gotify.example", token: { set: true } }, about: {}, schema: { schema: 1, id: "seerr.notifications.gotify", title: "Gotify",
      groups: [{ id: "gotify", title: "Gotify", fields: [{ key: "on", kind: "switch", label: "Send messages by Gotify" }, { key: "url", kind: "address", label: "Gotify address" },
        { key: "token", kind: "secret", label: "Application token" }] }] } } };
  const re = new RegExp(`/api/shared/${app}`);
  const shared = (route) => {
    const tail = new URL(route.request().url()).pathname.replace(re, "");
    return made[tail] ? route.fulfill({ contentType: "application/json", body: JSON.stringify(made[tail]) }) : route.continue();
  };
  const where = `settings-plugin.html?id=${app}`;
  try {
    await page.route(/\/api\/plugins$/, list);
    await page.route(re, shared);
    await page.goto(`${base}/${where}`);
    await page.getByRole("tab", { name: "Administration" }).click().catch(() => {});
    const reads = app === "wizarr" ? ["Read the people", "Read the invitations"] : ["Read the people", "Read the scheduled tasks", "Read the notifications"];
    await page.getByRole("button", { name: reads[0] }).waitFor();
    for (const label of reads) { await page.getByRole("button", { name: label }).click(); await page.waitForTimeout(400); }
    await axe(`${where}, shared parts`, "light");
    await structure(`${where}, shared parts`);
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe(`${where}, shared parts`, "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe(`${where}, shared parts`, "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
    const [button, title] = app === "wizarr" ? ["Make an invitation", "Make an invitation"] : ["Change Gotify", "Gotify"];
    await page.getByRole("button", { name: button, exact: true }).click();
    await page.getByRole("dialog", { name: title }).getByRole("button", { name: "Save changes" }).waitFor();
    await axe(`${where}, ${title}`, "light");
    await structure(`${where}, ${title}`);
    await page.keyboard.press("Escape");
    await page.waitForTimeout(300);
    const focus = await page.evaluate(() => document.activeElement?.textContent?.trim());
    if (focus !== button) add(`${where}, ${title}`, "focus", "error", `after Escape focus was on "${focus}", not ${button}`);
    console.log(`checked ${Name}'s shared parts`);
  } catch (e) { add(where, "page", "error", why(e)); }
  await page.unroute(/\/api\/plugins$/, list);
  await page.unroute(re, shared);
}


// Downloading without a VPN (DASH-440): the set-up's VPN step with Continue without a VPN chosen, and its warning,
// an alert dialog, in Light, Dark and High contrast; then Settings, Downloads, VPN with Remove the VPN's warning.
if (!pages.length || pages.some((p) => p.includes("install-apps") || p.includes("settings-downloads"))) {
  const themes = async (name) => {
    await axe(name, "light");
    await structure(name);
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe(name, "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe(name, "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
  };
  try {
    await page.goto(`${base}/install-apps.html?wizard=1`);
    await settle();
    const go = async (name) => { await page.getByRole("button", { name, exact: true }).last().click(); await page.waitForTimeout(900); };
    await go("Begin");
    const without = page.getByRole("radio", { name: /Continue without a VPN/ });
    for (let i = 0; i < 4 && !(await without.count()); i++) await go("Continue");
    await without.check();
    await themes("install-apps.html, VPN step without a VPN");
    await go("Continue");
    await page.locator("dialog[open][role=alertdialog]").waitFor({ timeout: 5000 });
    await page.waitForTimeout(300);
    await themes("install-apps.html, Continue without a VPN warning");
    await page.keyboard.press("Escape");
    await page.goto(`${base}/settings-downloads.html`);
    await settle();
    await page.locator("#dl-vpn-remove-pw").fill(password);
    await page.getByRole("button", { name: "Remove the VPN" }).click();
    await page.locator("dialog[open][role=alertdialog]").waitFor({ timeout: 5000 });
    await page.waitForTimeout(300);
    await themes("settings-downloads.html, Remove the VPN warning");
    await page.keyboard.press("Escape");
    console.log("checked the no-VPN warning");
  } catch (e) { add("install-apps.html / settings-downloads.html, no-VPN warning", "page", "error", why(e)); }
}

// Connect a cloud service (DASH-452): each step of the wizard, both ways to sign in, and Test connection's result,
// in Light, Dark and High contrast, with their structure. Stand-ins only; the phone is approved at the example
// server's stand-in on its port + 2.
if (!pages.length || pages.some((p) => p.includes("settings-general-backup"))) {
  const themes = async (name) => {
    await axe(name, "light");
    await structure(name);
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe(name, "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe(name, "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
  };
  try {
    // Where backups go (several places, 26 November 2026): the list, a form in a slide-out, the wizard opened from a
    // service in Add a place, each step, and Test beside a place.
    await page.goto(`${base}/settings-general-backup.html#bk-copies-h`);
    await settle();
    await page.locator("#place-on-main").waitFor();
    await themes("settings-general-backup.html, Where backups go");
    await page.evaluate(() => { window.scrollTo(0, 0); document.querySelector("#place-add-smb").click(); });
    await page.locator("#place-smb").waitFor();
    await themes("Where backups go, add a network share");
    await page.keyboard.press("Escape");
    await page.waitForFunction(() => !document.querySelector(".side-panel"));
    await page.evaluate(() => { window.scrollTo(0, 0); document.querySelector("#place-add-drive").click(); });
    await page.locator("#cloud-way").waitFor();
    await page.locator("input[name=cloud-way][value=browser]").check();
    await page.locator("#cloud-open-signin").waitFor();
    await themes("Connect a cloud service, Google Drive, Complete in this browser");
    await page.locator("input[name=cloud-way][value=phone]").check();
    await page.locator(".qr-card").waitFor();
    await themes("Connect a cloud service, Google Drive, Complete on the phone");
    const code = (await page.locator(".device-code__chars").innerText()).trim();
    await page.request.get(base.replace(/:(\d+)$/, (_, p) => `:${Number(p) + 2}`) + `/device/approve?user_code=${encodeURIComponent(code)}`);
    await page.locator("#cloud-folder-list .check").first().waitFor({ timeout: 20000 });
    await themes("Connect a cloud service, choose the folder");
    await page.locator("#cloud-next").click();
    await page.locator("#cloud-test-box .notice").waitFor();
    await themes("Connect a cloud service, test");
    await page.locator("#cloud-next").click();
    await page.locator("#cloud-keep:visible").waitFor();
    await themes("Connect a cloud service, how many to keep");
    await page.locator("#cloud-next").click();
    await page.locator("#cloud-step-check .wizard-summary--check").waitFor();
    await themes("Connect a cloud service, Check your answers");
    await page.locator("#cloud-password").fill(password);
    await page.locator("#cloud-save-go").click();
    await page.locator(".side-panel").waitFor({ state: "detached" });
    await page.locator("[id^=place-test-]").last().click();
    await page.waitForFunction(() => ![...document.querySelectorAll("[id^=place-test-]")].some((b) => b.disabled));
    await themes("settings-general-backup.html, Test connection result");
    // Opened without scrolling the page, so nothing on the page behind sits half under the sticky header.
    await page.evaluate(() => { window.scrollTo(0, 0); document.querySelector("#place-add-webdav").click(); });
    await page.locator("#cloud-details").waitFor();
    await themes("Connect a cloud service, Nextcloud details");
    await page.keyboard.press("Escape");
    console.log("checked Where backups go and Connect a cloud service");
  } catch (e) { add("settings-general-backup.html, Where backups go", "page", "error", why(e)); }
  // Full backups with Checked and Restore, the restore dialog (also with an error under a field), the restore while
  // it runs and when it ends (DASH-381, DASH-387); Reelix's backup settings and the folder choice (DASH-385, DASH-386).
  // The example server restores and moves nothing.
  try {
    await page.goto(`${base}/settings-general-backup.html#bk-full-h`);
    await settle();
    await page.locator("#full-list li[data-key]").first().waitFor();
    await page.locator("#full-list").scrollIntoViewIfNeeded();
    await themes("settings-general-backup.html, full backups with Checked and Restore");
    await page.locator("#full-list li[data-key] button").nth(1).click();
    await page.locator("#restore-full-pw").waitFor();
    await themes("Restore a full backup, the dialog");
    await page.locator("#restore-full-pw").fill("not the backup password");
    await page.locator("#restore-full-mine").fill(password);
    await page.locator("dialog .dialog__foot .btn--danger").click();
    await page.locator("#restore-full-pw[aria-invalid=true]").waitFor();
    await themes("Restore a full backup, a wrong backup password");
    await page.locator("#restore-full-pw").fill("made-up backup");
    await page.locator("#restore-full-mine").fill(password);
    await page.locator("dialog .dialog__foot .btn--danger").click();
    await page.locator("#full-restore-state .notice").waitFor();
    await axe("Restore a full backup, restoring", "light");
    await page.locator("#full-restore-state .notice[data-tone=success]").waitFor({ timeout: 20000 });
    await themes("Restore a full backup, restored");
    await page.getByRole("tab", { name: "Reelix's backups" }).click();  // its own tab
    await page.getByRole("button", { name: "Show Reelix's backups" }).click();
    await page.locator("#rs-password").fill("made-up");
    await page.keyboard.press("Enter");
    await page.locator("#rs-place").waitFor();
    await page.locator("#rs-every").selectOption("14");
    await page.locator("#rs-every + .saved-note:not([hidden])").waitFor();
    await themes("Reelix's backups, the settings with a saved note");
    await page.locator("#rs-place").selectOption("media");
    await page.locator("[data-restart-notice]").waitFor();
    await themes("Reelix's backups, the new folder waits for a restart");
    await page.locator("#rs-backups li.row button").first().click();
    await page.getByRole("dialog", { name: "Restore this Reelix backup?" }).waitFor();
    await themes("Reelix's backups, the restore dialog");
    await page.keyboard.press("Escape");
    await page.evaluate(async () => {
      await api("/api/reelix/admin/system/backup-place", { method: "POST", body: { password: "made-up", place: "settings" } });
      await api("/api/reelix/admin/system/backup-settings", { method: "POST", body: { password: "made-up", every: 7, keep: 5 } });
    });
    console.log("checked full backups and Reelix's backups");
  } catch (e) { add("settings-general-backup.html, full backups and Reelix's backups", "page", "error", why(e)); }
}

// DASH-512: the sign-in page in each state it can be in: the two-step code after the password, a single sign-on button
// beside the password, and single sign-on alone. Set up through the settings API (the example server takes 123456 as
// the right code), looked at as someone who has not signed in, then put back.
try {
  await page.goto(`${base}/settings-security-signin.html`);
  await settle();
  const call = (path, body) => page.evaluate(([p, b]) => api(p, { method: "POST", body: b }), [path, body]);
  await call("/api/security/totp/start", { password });
  await call("/api/security/totp/confirm", { code: "123456" });
  const anon = await (await browser.newContext({ viewport: { width: 1280, height: 860 }, bypassCSP: true })).newPage();
  const axeOn = async (name, mode) => {
    await anon.addScriptTag({ content: AXE });
    const r = await anon.evaluate(async () => (await window.axe.run(document, { runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"] }, resultTypes: ["violations"] }))
      .violations.map((v) => ({ id: v.id, impact: v.impact, help: v.help, nodes: v.nodes.length, where: v.nodes.slice(0, 3).map((n) => n.target.join(" ")).join(" | ") })));
    for (const v of r) add(name, `axe ${mode}`, v.id, `${v.impact}: ${v.help} (${v.where})`, v.nodes);
  };
  for (const scheme of ["light", "dark"]) {
    await anon.emulateMedia({ colorScheme: scheme });
    await anon.goto(`${base}/login.html`);
    await anon.locator("#password").fill(password);
    await anon.locator("#password").press("Enter");
    await anon.locator("#code").waitFor({ state: "visible", timeout: 8000 });
    await anon.waitForTimeout(400);
    if (!(await anon.evaluate(() => document.activeElement?.id === "code"))) add("login.html, the two-step code", "keyboard", "focus-moves", "focus did not move to the code field");
    if (!(await anon.evaluate(() => /Password accepted/.test(document.getElementById("announcer")?.textContent || "")))) add("login.html, the two-step code", "screen reader", "live-region", "the step is not announced");
    await axeOn("login.html, the two-step code", scheme);
    await anon.locator("#code").fill("000000");
    await anon.locator("#code").press("Enter");
    await anon.waitForTimeout(700);
    if (!(await anon.evaluate(() => { const e = document.getElementById("code"); return e?.getAttribute("aria-invalid") === "true" && /code-error/.test(e.getAttribute("aria-describedby") || "") && document.activeElement === e; })))
      add("login.html, the two-step code", "screen reader", "error-tied-to-field", "a wrong code is not tied to its field with focus on it");
    await axeOn("login.html, the two-step code, with an error", scheme);
  }
  await call("/api/security/totp/off", { password });
  await call("/api/security/oidc/enable", { password, enabled: true });
  for (const [label, off] of [["a single sign-on button", false], ["single sign-on alone", true]]) {
    if (off) await call("/api/security/password-login", { password, allowed: false });
    await anon.emulateMedia({ colorScheme: "light" });
    await anon.goto(`${base}/login.html`);
    await anon.waitForTimeout(900);
    if (!(await anon.getByRole("link", { name: /Sign in with Authentik/ }).count())) add(`login.html, ${label}`, "page", "sso-button", "no sign-in button for the provider");
    if (off && (await anon.locator("#login-form").isVisible())) add(`login.html, ${label}`, "page", "password-form", "the password form is shown while the password is off");
    await axeOn(`login.html, ${label}`, "light");
    await anon.emulateMedia({ colorScheme: "dark" });
    await anon.reload();
    await anon.waitForTimeout(700);
    await axeOn(`login.html, ${label}`, "dark");
  }
  await call("/api/security/oidc/enable", { password, enabled: false });  // also allows the password again
  await anon.context().close();
  console.log("checked the sign-in page's states");
} catch (e) { add("login.html, its states", "page", "error", why(e)); }

// Slide-out and dialog behaviour (once; every page uses the same code): Display, then a confirm dialog.
await page.goto(`${base}/settings-general.html`);
await settle();
const display = page.getByRole("button", { name: /Display/ }).first();
await display.focus();
await page.keyboard.press("Enter");
await page.waitForTimeout(400);
const inPanel = async () => page.evaluate(() => !!document.activeElement?.closest("#side-panel, .side-panel, [role=dialog]"));
if (!(await inPanel())) add("Display slide-out", "keyboard", "focus-moves-in", "focus did not move into the slide-out");
let left = false;
for (let i = 0; i < 30; i++) { await page.keyboard.press("Tab"); if (!(await inPanel())) { left = true; break; } }
if (left) add("Display slide-out", "keyboard", "focus-trapped", "Tab left the open slide-out");
await page.keyboard.press("Escape");
await page.waitForTimeout(400);
const back = await page.evaluate(() => /Display/.test(document.activeElement?.textContent || ""));
if (!back) add("Display slide-out", "keyboard", "focus-returns", "focus did not return to Display after Escape");

// Forced colours (Windows High Contrast): focus rings must survive.
await page.emulateMedia({ forcedColors: "active" });
await page.goto(`${base}/settings-general.html`);
await settle();
let noRing = 0;
for (let i = 0; i < 15; i++) {
  await page.keyboard.press("Tab");
  const ok = await page.evaluate(() => { const cs = getComputedStyle(document.activeElement); return cs.outlineStyle !== "none" && parseFloat(cs.outlineWidth) > 0; });
  if (!ok) noRing++;
}
if (noRing) add("settings-general.html", "forced colours", "focus-visible", `${noRing} of 15 Tab stops have no outline in forced colours`);
await page.emulateMedia({ forcedColors: "none" });

// Reduced motion: transitions and animations become instant.
await page.emulateMedia({ reducedMotion: "reduce" });
await page.goto(`${base}/index.html`);
await settle();
const moving = await page.evaluate(() => [...document.querySelectorAll("*")].filter((e) => {
  const cs = getComputedStyle(e);
  const t = Math.max(...cs.transitionDuration.split(",").map(parseFloat)) * 1000;
  const a = cs.animationName !== "none" ? Math.max(...cs.animationDuration.split(",").map(parseFloat)) * 1000 : 0;
  return t > 50 || a > 50;
}).slice(0, 5).map((e) => e.className || e.tagName));
if (moving.length) add("index.html", "motion", "reduced-motion", moving.join(", "), moving.length);

// Sign in with Plex (DASH-595): the Add an app panel for Plex, with the code shown, in Light, Dark and High contrast.
if (!pages.length || pages.some((p) => p.includes("settings.html"))) {
  try {
    await page.goto(`${base}/settings.html`);
    await settle();
    await page.click("#add-service");
    await page.locator("#service-form select[name=type]").selectOption("plex");
    await page.getByRole("button", { name: "Sign in with Plex" }).click();
    await page.locator(".plex-code").waitFor({ timeout: 5000 });
    const name = "settings.html, Sign in with Plex (the code)";
    await axe(name, "light");
    await structure(name);
    await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
    await page.waitForTimeout(150);
    await axe(name, "dark");
    await page.evaluate(() => { document.documentElement.removeAttribute("data-theme"); document.documentElement.classList.add("pref-contrast"); });
    await page.waitForTimeout(150);
    await axe(name, "high contrast");
    await page.evaluate(() => document.documentElement.classList.remove("pref-contrast"));
  } catch (e) { add("settings.html, Sign in with Plex", "page", "error", why(e)); }
}

await browser.close();
fs.writeFileSync(process.env.OUT || "/work/a11y.json", JSON.stringify(findings, null, 1));
const by = {};
for (const f of findings) { const k = `${f.area} · ${f.rule}`; by[k] = by[k] || { pages: new Set(), n: 0 }; by[k].pages.add(f.page); by[k].n += f.count; }
console.log(`\n== ${findings.length} findings on ${ALL.length} pages`);
for (const [k, v] of Object.entries(by).sort((a, b) => b[1].pages.size - a[1].pages.size)) console.log(`${String(v.pages.size).padStart(3)} pages  ${k}  (${v.n})`);
