// Layout shift per page (DASH-950): loads each page, records the layout-shift entries that are not caused by input,
// and writes /work/shift-<label>.json. Desktop 1280 and phone 390. Nothing real is read: made-up data.
import { chromium } from "playwright";
import fs from "fs";
const base = process.env.BASE, label = process.env.LABEL || "run";
const password = fs.readFileSync(process.env.PASSWORD_FILE, "utf8").trim();
const pages = fs.readFileSync("/work/pages.txt", "utf8").split("\n").filter(Boolean);
const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 1280, height: 860 } });
await ctx.addInitScript(() => {
  window.__shift = { v: 0, parts: [] };
  new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) {
    window.__shift.v += e.value;
    window.__shift.parts.push({ v: +e.value.toFixed(3), t: Math.round(e.startTime), n: (e.sources || []).slice(0, 2).map((s) => { const n = s.node; return n && n.nodeType === 1 ? n.tagName.toLowerCase() + (n.id ? "#" + n.id : "") + (n.className && typeof n.className === "string" ? "." + n.className.trim().split(/\s+/).slice(0, 2).join(".") : "") : "text"; }) });
  } }).observe({ type: "layout-shift", buffered: true });
});
await ctx.addInitScript(() => {
  window.__grow = new Map();
  const ro = new ResizeObserver((es) => { for (const e of es) { const h = e.contentRect.height, o = window.__grow.get(e.target); if (!o) window.__grow.set(e.target, { a: h, b: h }); else o.b = h; } });
  const seen = new WeakSet();
  const scan = () => { const m = document.querySelector("main"); if (!m) return; for (const n of m.querySelectorAll("*")) if (!seen.has(n)) { seen.add(n); ro.observe(n); } };
  new MutationObserver(scan).observe(document, { childList: true, subtree: true });
  document.addEventListener("DOMContentLoaded", scan);
});
const page = await ctx.newPage();
await page.goto(`${base}/login.html`);
await page.fill("input[type=password]", password);
await page.keyboard.press("Enter");
await page.waitForURL((u) => !u.pathname.includes("login"), { timeout: 15000 });
const res = [];
for (const size of [{ n: "desk", width: 1280, height: 860 }, { n: "phone", width: 390, height: 844 }]) {
  await page.setViewportSize({ width: size.width, height: size.height });
  for (const p of pages) {
    try {
      await page.goto(`${base}/${p}`, { waitUntil: "load", timeout: 20000 });
      await page.waitForTimeout(2500);
      const s = await page.evaluate(() => { const g = [...window.__grow].map(([n, o]) => ({ d: Math.round(o.b - o.a), n: n.tagName.toLowerCase() + (n.id ? "#" + n.id : "") + (typeof n.className === "string" && n.className ? "." + n.className.trim().split(/\s+/)[0] : ""), k: n.getElementsByTagName("*").length })).filter((x) => Math.abs(x.d) > 8).sort((a, b) => a.k - b.k || Math.abs(b.d) - Math.abs(a.d)).slice(0, 4); return { ...window.__shift, g }; });
      res.push({ p, size: size.n, cls: +s.v.toFixed(3), grow: s.g, top: s.parts.sort((a, b) => b.v - a.v).slice(0, 3) });
    } catch (e) { res.push({ p, size: size.n, fail: String(e).slice(0, 120) }); }
  }
}
fs.writeFileSync(`/work/shift-${label}.json`, JSON.stringify(res, null, 1));
for (const sz of ["desk", "phone"]) { const r = res.filter((x) => x.size === sz && !x.fail); console.log(sz, "pages", r.length, ">0.1:", r.filter((x) => x.cls > 0.1).length, ">0.25:", r.filter((x) => x.cls > 0.25).length, "fail:", res.filter((x) => x.size === sz && x.fail).length); }
await browser.close();
