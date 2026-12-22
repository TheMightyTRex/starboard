// System overview: summary tiles that say a warning in words, Needs attention (each warning opens a
// slide-out with the full message), then charts over the chosen time range. Charts update in place.

let range = null;
let config = null;
const charts = {};

function checkAgainLabel(button) { button.replaceChildren(icon("refresh-cw"), el("span", { text: "Check now" })); }

const tempTone = (c) => (c == null ? null : c >= 85 ? ["danger", "Very hot"] : c >= 75 ? ["warning", "Hot"] : null);
const busyTone = (pct, word) => (pct >= 90 ? ["warning", word] : null);

function uptime(seconds) {
  if (!seconds) return "Up for an unknown time";
  const d = Math.floor(seconds / 86400), h = Math.floor((seconds % 86400) / 3600);
  return d ? `Up ${plural(d, "day", "days")}` : `Up ${plural(h, "hour", "hours")}`;
}

// Needs attention ---------------------------------------------------------------------------------

const TONE_ORDER = { danger: 0, warning: 1, info: 2 };

function warnings(health, disks) {
  const byId = Object.fromEntries((config?.services || []).map((s) => [s.id, s]));
  const byName = Object.fromEntries((config?.services || []).map((s) => [s.name, s]));
  const items = [];
  for (const e of health.errors || []) {
    const s = byId[e.service];
    const name = s?.name || e.service;
    items.push({ key: `error:${e.service}`, kind: "error", tone: "danger", word: "Not responding", service: s, name,
      title: `${name} is not responding`, meta: `${name} · asked at ${timeNow()}`, message: e.message });
  }
  for (const h of health.items || []) {
    const tone = h.level === "error" ? "danger" : h.level === "warning" ? "warning" : "info";
    items.push({ key: `app:${h.service_name}:${h.message}`, kind: "app", tone, word: tone === "danger" ? "Error" : tone === "warning" ? "Needs attention" : "Note",
      service: byId[h.service] || byName[h.service_name], name: h.service_name, title: h.message, meta: `${h.service_name} · from its own health check`, message: h.message, fix: h.fix });
  }
  for (const d of disks?.disks || []) {
    if (d.passed !== false && !d.problems.length) continue;
    const name = `${d.model}${d.device ? ` (${d.device.replace("/dev/", "")})` : ""}`;
    items.push({ key: `disk:${d.serial || d.device || d.model}`, kind: "disk", tone: d.passed === false ? "danger" : "warning",
      word: d.passed === false ? "Failing" : "Needs attention",
      title: d.passed === false ? `${name} failed its health check` : `${name}: ${d.problems.map((p) => `${p.value.toLocaleString("en-GB")} ${p.name.toLowerCase()}`).join(", ")}`,
      meta: `Disk health · report from ${formatDate(d.checked * 1000, true)}` });
  }
  return items.sort((a, b) => TONE_ORDER[a.tone] - TONE_ORDER[b.tone]);
}

function openWarning(item, opener) {
  const s = item.service;
  const facts = item.kind === "error"
    ? [["App", item.name], ["What happened", "Starboard asked for its warnings and had no answer"], ["Asked at", timeNow()]]
    : [["From", `${item.name}'s own health check`], ["Level", item.word], ["Checked at", timeNow()]];
  sidePanel({
    title: item.kind === "error" ? `${item.name} is not responding` : `Warning from ${item.name}`,
    opener,
    body: [
      headChip(item.word, item.tone),
      el("p", { class: "sys-message", text: item.message }),
      el("dl", { class: "facts" }, facts.flatMap(([k, v]) => [el("dt", { text: k }), el("dd", { text: v })])),
      item.kind === "error" ? el("p", { class: "small muted", text: "Check that the app is running and that its address in Settings, Apps, Manage apps is right." }) : null,
      item.fix ? el("p", {}, el("a", { href: item.fix.href, text: `Put it right in ${item.fix.label}` })) : null,
    ],
    foot: [
      s?.link ? el("a", { class: "btn btn--primary", href: reachableUrl(s.link), target: "_blank", rel: "noopener noreferrer" },
        icon("external-link"), el("span", { text: `Open ${item.name}` }), el("span", { class: "visually-hidden", text: " (opens in a new tab)" })) : null,
      el("a", { class: "btn", href: "/index.html", text: "View in Apps" }),
    ].filter(Boolean),
  });
}

function warningRow(item) {
  const lead = item.service ? appIcon(item.service, "app-icon") : el("span", { class: "app-icon", "aria-hidden": "true" }, icon(item.kind === "disk" ? "hard-drive" : "circle-alert"));
  const titleControl = item.kind === "disk"
    ? el("a", { href: "/system-disks.html", text: item.title })
    : el("button", { type: "button", "aria-haspopup": "dialog", text: item.title, onclick: (e) => openWarning(item, e.currentTarget) });
  return el("li", { class: "row row--opens sys-row--lead" }, lead,
    el("div", {}, el("p", { class: "row__title clamp-2" }, titleControl), el("p", { class: "row__meta", text: item.meta })),
    el("div", { class: "row__side" }, chip(item.word, item.tone)));
}

function renderWarnings(items) {
  const box = $("#health");
  const panel = $("#health-panel");
  panel.removeAttribute("aria-busy");
  const worst = items.some((i) => i.tone === "danger") ? "danger" : items.some((i) => i.tone === "warning") ? "warning" : null;
  if (worst) panel.dataset.tone = worst; else delete panel.dataset.tone;
  if (!items.length) {
    box.replaceChildren(el("div", { class: "empty" }, icon("circle-check", 32),
      el("h3", { text: "Nothing needs attention" }), el("p", { text: "Your apps and disks report no problems." })));
    return;
  }
  let list = $("ul.rows", box);
  if (!list) { list = el("ul", { class: "rows" }); box.replaceChildren(list); }
  renderKeyed(list, items, (i) => i.key, (item) => warningRow(item));
}

// A stat tile with the design system's gauge (20 November 2026): one value against its most, the value in words in the
// middle and the arc in the warning or danger colour past its limits, with the status chip under it, so the state is
// never colour alone. The drawing is hidden from screen readers; they read the value and the label.
function gaugeTile(value, label, tone, { max = 100, unit = "%", warn, danger } = {}) {
  const [t, word] = Array.isArray(tone) ? tone : [tone, null];
  const arc = (cls) => svgEl("path", { class: cls, d: "M10 60 A50 50 0 0 1 110 60", pathLength: "100" });
  const svg = svgEl("svg", { class: "gauge__svg", viewBox: "0 0 120 66", "aria-hidden": "true", focusable: "false" });
  svg.append(arc("gauge__track"), arc("gauge__fill"));
  const gauge = el("div", { class: "gauge", "data-max": String(max), "data-warn": warn ?? null, "data-danger": danger ?? null },
    el("div", { class: "gauge__dial" }, svg, el("span", { class: "gauge__value" })), el("span", { class: "gauge__label", text: label }));
  SharedComponents.gauge(gauge, value, { max, unit });
  return el("div", { class: "stat", "data-tone": t || null }, gauge, word ? chip(word, t) : null);
}

// Charts ------------------------------------------------------------------------------------------

function makeCharts() {
  const base = { level: 3, points: [] };
  Object.assign(charts, serverCharts(base));
  $("#charts").replaceChildren(charts.cpu, charts.mem, charts.temp, charts.net);
}

async function load() {
  try {
    const [sys, hist, health, disks] = await Promise.all([
      api("/api/system"), api(`/api/history?hours=${range.value}`), api("/api/health"),
      api("/api/disk-health").catch(() => null)]);
    const points = hist.points || [];
    const last = points[points.length - 1] || {};
    const memUsed = sys.memory.total - sys.memory.available;
    const memPct = sys.memory.total ? (memUsed / sys.memory.total) * 100 : 0;
    const temp = last.temp;
    const load1 = sys.load.length ? sys.load[0] : null;
    $("#stats").replaceChildren(
      points.length ? gaugeTile(last.cpu, "Processor", busyTone(last.cpu, "Busy"), { warn: 90 })
        : statTile("Not recorded yet", "Processor"),
      gaugeTile(memPct, `Memory, ${formatBytes(memUsed)} used of ${formatBytes(sys.memory.total)}`, busyTone(memPct, "Nearly full"), { warn: 90 }),
      temp != null ? gaugeTile(temp, "Processor temperature", tempTone(temp), { max: 100, unit: " °C", warn: 75, danger: 85 })
        : statTile("Not reported", "Processor temperature"),
      statTile(load1 != null ? load1.toFixed(1) : "Not reported", `Load, ${plural(sys.cpus, "thread", "threads")}`, load1 > sys.cpus ? ["warning", "Busy"] : null));

    const items = warnings(health, disks);
    renderWarnings(items);

    const span = RANGE_WORDS[hist.hours] || "the last hour";
    $("#range-title").textContent = span.replace(/^the l/, "L");
    const latest = points[points.length - 1];
    charts.cpu.update({ points, span, tone: latest ? busyTone(latest.cpu, "Busy") : null });
    charts.mem.update({ points, span, tone: latest ? busyTone(latest.mem, "Nearly full") : null });
    const tempPoints = points.filter((p) => p.temp != null);
    charts.temp.hidden = !tempPoints.length;
    if (tempPoints.length) charts.temp.update({ points: tempPoints, span, tone: tempTone(temp) });
    charts.net.update({ points, span });

    const count = items.filter((i) => i.tone !== "info").length;
    $("#system-summary").textContent = `${uptime(sys.uptime_seconds)} · ${count ? plural(count, "warning", "warnings") : "no warnings"} · updated at ${timeNow()}`;
  } catch (e) {
    $("#system-summary").textContent = `Could not load the system details: ${e.message}`;
  }
}

// Jellyfin: its own state, who is watching now (and whether the server is converting it), and what was added.
// Shown only when a Jellyfin app has an API key.
function ago(iso) {
  const mins = Math.round((Date.now() - new Date(iso)) / 60000);
  if (mins < 60) return `${mins} ${mins === 1 ? "minute" : "minutes"} ago`;
  const hours = Math.round(mins / 60);
  if (hours < 48) return `${hours} ${hours === 1 ? "hour" : "hours"} ago`;
  return new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "short" });
}

function renderJellyfin(j) {
  const panel = $("#jellyfin-panel");
  panel.hidden = !j?.configured;
  if (panel.hidden) return;
  $("#jellyfin-title").textContent = j.name;
  $("#jellyfin-sub").textContent = `Version ${j.version}`;
  const state = [];
  if (j.restart) state.push(chip(...STATUS.restartNeeded));
  if (j.update) state.push(chip(...STATUS.updateAvailable));
  if (!j.restart && !j.update) state.push(chip(...STATUS.upToDate));
  $("#jellyfin-state").replaceChildren(...state);  // beside the name, on the heading's line
  renderJellyfinRestart(j);
  const facts = [];
  if (j.channels != null) facts.push(el("dt", { text: "Live TV" }), el("dd", { text: `${j.channels} ${j.channels === 1 ? "channel" : "channels"}` }));
  if (j.guide) facts.push(el("dt", { text: "TV guide" }), el("dd", { text: j.guide.state === "Running" ? "Updating now" : j.guide.finished ? `Updated ${ago(j.guide.finished)}${j.guide.result && j.guide.result !== "Completed" ? ` (${j.guide.result.toLowerCase()})` : ""}` : "Never updated" }));
  const playing = j.playing.length
    ? el("ul", { class: "rows" }, j.playing.map((p) => el("li", { class: "row row--no-lead" },
      el("div", {}, el("div", { class: "row__title", text: p.series ? `${p.series}: ${p.title}` : p.title }),
        el("div", { class: "row__meta", text: [p.user, p.device, p.progress != null ? `${p.progress}% through` : ""].filter(Boolean).join(" · ") })),
      el("div", { class: "row__side" }, p.paused ? chip(...STATUS.paused) : null,
        p.transcoding ? chip("Converting", "warning") : chip("Direct play", "success")))))
    : el("p", { class: "muted", text: "Nobody is watching or listening." });
  const added = el("ul", { class: "rows" }, j.added.slice(0, 8).map((a) => el("li", { class: "row row--no-lead" },
    el("div", {}, el("div", { class: "row__title", text: a.series ? `${a.series}: ${a.title}` : a.title }),
      el("div", { class: "row__meta", text: [{ Movie: "Film", Episode: "Episode", MusicAlbum: "Album", AudioBook: "Audiobook", Book: "Book" }[a.type] || a.type, ago(a.when)].join(" · ") })))));
  $("#jellyfin").replaceChildren(...[
    facts.length ? el("dl", { class: "facts" }, facts) : null,
    el("h3", { text: `Playing now${j.playing.length ? `, ${j.playing.length}` : ""}` }), playing,
    j.playing.some((p) => p.transcoding) ? el("p", { class: "small muted", text: "Converting uses the processor; direct play does not." }) : null,
    el("h3", { text: "Recently added" }), j.added.length ? added : el("p", { class: "muted", text: "Nothing added yet." })].filter(Boolean));
}

// Restart needed: Restart Jellyfin under the heading, only while Jellyfin says so and can restart itself (DASH-470).
// A restart in progress, or its result, is kept when the panel is drawn again, so focus and the status stay.
function renderJellyfinRestart(j) {
  const slot = $("#jellyfin-restart");
  const kept = $("[data-restart]", slot);
  if (kept?.dataset.state === "working") return;
  if (j.restart && j.can_restart) {
    if (!kept || kept.dataset.state === "done") {
      slot.replaceChildren(restartNotice({ title: `${j.name} needs a restart`, text: JELLYFIN_RESTART_WHY.replace(/^Jellyfin/, j.name),
        ...jellyfinRestart(j.name, async () => { await loadJellyfin(true); return null; }) }));
    }
  } else if (kept?.dataset.state !== "done") {
    slot.replaceChildren();
  }
  slot.hidden = !slot.children.length;  // no empty row in the panel's grid
}

async function loadJellyfin(fresh = false) {
  try { renderJellyfin(await api(fresh ? "/api/jellyfin?fresh=1" : "/api/jellyfin")); }
  catch (e) { $("#jellyfin-panel").hidden = false; $("#jellyfin").replaceChildren(el("p", { class: "muted", text: `Could not ask Jellyfin: ${e.message}` })); }
}

// Server jobs: what the host's job runner reports, with Run now. Starboard only asks; the job runs on the host.
const JOB_WORDS = { done: ["Finished", "success"], failed: ["Failed", "danger"], running: ["Running", "info"], waiting: ["Waiting to start", "neutral"] };
let jobTimer = null;

function renderJobs(d) {
  // Plug-ins' jobs (DASH-330) sit with the server's, each with its own Run now.
  const fromPlugins = (d.plugin_jobs || []).map((j) => ({ name: j.key, title: j.title, status: j.status, summary: [j.when, j.summary].filter(Boolean).join(" · "),
    finished: j.finished, run: j.enabled && !j.task ? `/api/plugins/${j.plugin}/jobs/${j.job}` : "",
    link: j.task ? `/settings-plugin.html?id=${encodeURIComponent(j.plugin)}` : "" }));
  d = { ...d, items: [...(d.configured ? d.items : []), ...fromPlugins] };
  $("#jobs-panel").hidden = !d.items.length;
  renderKeyed($("#jobs"), d.items, (j) => j.name, (j) => {
    const [words, tone] = JOB_WORDS[j.status] || ["Not run yet", "muted"];
    const finished = j.finished ? new Date(j.finished * 1000).toLocaleString("en-GB", { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "";
    const busy = j.status === "running" || j.status === "waiting";
    return el("li", { class: "row row--no-lead", "data-key": j.name },
      el("div", {}, el("div", { class: "row__title", text: j.title }),
        el("div", { class: "row__meta", text: [j.summary, finished && !busy ? `finished ${finished}` : ""].filter(Boolean).join(" · ") })),
      el("div", { class: "row__side" }, chip(words, tone),
        (j.run !== undefined ? j.run : d.can_run) ? el("button", { type: "button", class: "btn", disabled: busy, onclick: () => runJob(j) },
          icon("play"), "Run now", el("span", { class: "visually-hidden", text: ` ${j.title}` }))
          : j.link ? el("a", { class: "btn btn--quiet", href: j.link }, "Open its page", el("span", { class: "visually-hidden", text: ` for ${j.title}` })) : null),
      j.output ? el("details", { class: "disclosure" }, el("summary", { text: "What it found" }), el("div", { class: "disclosure__body" }, el("pre", { class: "code-block", text: j.output }))) : null);
  });
  const busy = d.items.some((j) => j.status === "running" || j.status === "waiting");
  clearTimeout(jobTimer);
  if (busy) jobTimer = setTimeout(() => whenVisible(loadJobs), 5000);  // only while a job runs
}

// Backups (27 November 2026): the answer to "can I get back?" on System, read once when the page opens (three small reads, no
// timer). The checks and Restore are on Settings, General, Backup/Logs, so each line there is a link to it.
async function loadBackups() {
  const panel = $("#backups-panel");
  let sch, full, copies;
  try {
    [sch, full, copies] = await Promise.all([api("/api/backup/schedule"), api("/api/backup/full").catch(() => null), api("/api/backup/copies").catch(() => null)]);
  } catch { return; }  // the page works without it
  const can = !!(full && full.installed && full.docker && !full.cannot);
  const st = full?.status || {};
  const lines = [];
  if (can) {
    if (st.state === "done" && st.finished) lines.push(["success", "circle-check", "Newest full backup", `${formatDate(st.finished * 1000, true)}. It was read back after it was made.`]);
    else if (st.state === "failed") lines.push(["danger", "circle-alert", "The last full backup did not finish", String(st.error || "").slice(0, 200)]);
    else if (st.state === "running") lines.push(["neutral", "refresh-cw", "A full backup is being made", st.step || ""]);
    else lines.push(["warning", "circle-alert", "No full backup has been made", "Make one under Settings, General, Backup/Logs."]);
    if (!sch.key) lines.push(["warning", "key-round", "Full backups by themselves are not set up", "Starboard needs a backup password kept as a key first."]);
    else if (sch.late) lines.push(["warning", "clock", "The newest full backup is late", "Read the last result on the backups page."]);
  } else lines.push(["neutral", "info", "Full backups are for servers Starboard set up", "Settings only backups still work."]);
  if (copies) {
    const safe = copies.safe || {};
    lines.push([safe.safe ? "success" : "warning", safe.safe ? "circle-check" : "circle-alert", safe.safe ? "Safe in other places" : "Only partly safe", (safe.words || "").replace(/^(Safe|Not yet safe): /, "").replace(/^./, (c) => c.toUpperCase())]);
  }
  panel.hidden = !lines.length;
  panel.querySelector("#backups-sum").replaceChildren(
    el("ul", { class: "rows" }, lines.map(([tone, ic, title, text]) => el("li", { class: "row row--no-lead" },
      el("div", {}, el("div", { class: "row__title", text: title }), el("div", { class: "row__meta", text: text })),
      el("div", { class: "row__side" }, chip(tone === "success" ? "Good" : tone === "danger" ? "Problem" : tone === "warning" ? "Needs attention" : "Note", tone === "neutral" ? "muted" : tone))))),
    el("div", { class: "actions" }, el("a", { class: "btn", href: "/settings-general-backup.html#bk-full-h", id: "backups-link" }, icon("archive"), "Check and restore backups")));
}

async function loadJobs() {
  try { renderJobs(await api("/api/jobs")); } catch { /* the page works without it */ }
}

async function runJob(j) {
  if (j.run) {  // a plug-in's job: started now, the list read again in a moment
    try { await api(j.run, { method: "POST" }); announce(`${j.title} started`); setTimeout(loadJobs, 1500); }
    catch (e) { problem(`Not started: ${e.message}`); }
    return;
  }
  try { renderJobs(await api(`/api/jobs/${j.name}`, { method: "POST" })); announce(`${j.title} asked to run`); }
  catch (e) { problem(`Not started: ${e.message}`); }
}

// Hardware video conversion check (DASH-515): a 2 second test picture through Jellyfin's own ffmpeg, run only when
// Test now is pressed. Nothing is asked at rest except the last answer this run of Starboard kept (no test).
const TRANSCODE_STATUS = { works: ["Works", "success"], fails: ["Does not work", "danger"], skipped: ["Not available", "muted"] };

function renderTranscode(r, note) {
  const box = $("#transcode");
  const go = el("button", { type: "button", class: "btn", id: "transcode-go" }, icon("play"), r ? "Test again" : "Test now");
  go.addEventListener("click", () => runTranscode(go));
  const status = el("p", { class: "small", id: "transcode-status", role: "status", tabindex: "-1" });
  status.hidden = !note;  // an empty line would leave a gap; it is shown when there is something to say
  if (note) status.textContent = note;
  const parts = [el("div", { class: "actions" }, go), status];
  if (r) {
    status.hidden = false;
    status.replaceChildren(el("strong", { text: r.summary }));
    parts.push(el("ul", { class: "rows", "aria-label": "Result for each way of converting video" }, r.encoders.map((e) => {
      const [words, chipTone] = TRANSCODE_STATUS[e.status] || TRANSCODE_STATUS.fails;
      const meta = [e.device ? `Device ${e.device}` : "", e.seconds != null && e.status === "works" ? (e.seconds < 1 ? "under a second" : `${e.seconds} seconds`) : ""].filter(Boolean).join(" · ");
      return el("li", { class: "row row--no-lead" },
        el("div", {}, el("div", { class: "row__title", text: e.name }), meta ? el("div", { class: "row__meta", text: meta }) : null,
          e.why ? el("p", { class: "small", text: e.why }) : null,
          e.fix ? el("p", { class: "small" }, el("strong", { text: "How to fix it: " }), e.fix) : null,
          e.detail && e.status === "fails" ? el("details", { class: "disclosure" }, el("summary", { text: "What ffmpeg said" }), el("div", { class: "disclosure__body" }, el("pre", { class: "code-block", text: e.detail }))) : null),
        el("div", { class: "row__side" }, chip(words, chipTone)));
    })));
    parts.push(el("p", { class: "small muted", text: `Tested ${new Date(r.checked_at * 1000).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" })} in the ${r.container} container, as ${r.user}, with ${r.clip}. No media was opened and nothing was changed.` }));
  } else {
    parts.push(el("p", { class: "small muted", text: "Starboard runs a short test picture through Jellyfin's own ffmpeg, once for each way of converting video: VAAPI, Intel Quick Sync, NVIDIA NVENC and software. It opens no media and changes nothing. It runs only when you press the button." }));
  }
  box.replaceChildren(...parts);
}

async function runTranscode(button) {
  button.disabled = true;
  button.setAttribute("aria-busy", "true");
  const wait = $("#transcode-status");
  wait.hidden = false;
  wait.textContent = "Testing. This takes up to a minute.";
  try {
    const { result } = await api("/api/system/transcode-check", { method: "POST" });
    renderTranscode(result);
    announce("Test finished. " + result.summary);
  } catch (e) {
    renderTranscode(null, `The test did not run: ${e.message}`);
  }
  const s = $("#transcode-status");
  s.focus();  // the result is where the person's attention goes
}

async function loadTranscode() {
  try { renderTranscode((await api("/api/system/transcode-check")).result); } catch { renderTranscode(null); }
}

// After an unexpected shutdown (DASH-88): Starboard's one check at start, as one notice until it is dismissed. Every
// result is in words with an icon, never colour alone. The same report goes out through Alerts.
async function loadRecovery() {
  const box = $("#recovery");
  let r = null;
  try { r = (await api("/api/system/recovery")).report; } catch { return; }
  if (!r) { box.replaceChildren(); return; }
  const tone = r.problems.length ? "warning" : null;
  const list = (title, items) => items.length ? [el("p", { class: "small" }, el("strong", { text: title })), el("ul", { class: "small" }, items.map((t) => el("li", { text: t })))] : [];
  const dismiss = el("button", { type: "button", class: "btn btn--quiet btn--compact" }, "Dismiss", el("span", { class: "visually-hidden", text: " the shutdown report" }));
  dismiss.addEventListener("click", async () => {
    dismiss.disabled = true;
    try {
      await api("/api/system/recovery/dismiss", { method: "POST" });
      box.replaceChildren();
      announce("Shutdown report dismissed.");
      $("h1")?.setAttribute("tabindex", "-1");
      $("h1")?.focus();
    } catch (e) { problem(e.message, dismiss); dismiss.disabled = false; }
  });
  box.replaceChildren(el("div", { class: "notice", "data-tone": tone, role: "status" }, icon(r.problems.length ? "triangle-alert" : "info"),
    el("div", { class: "notice__body" }, el("span", { class: "notice__title", text: r.title }),
      el("p", { text: r.problems.length ? "Starboard checked what a power cut can leave behind. Some things need you:" : "Starboard checked what a power cut can leave behind. Nothing needed fixing." }),
      ...list("Needs you", r.problems), ...list("Checked", r.checked), ...list("Put right", r.fixed)),
    dismiss));
}

startPage().then(async () => {
  checkAgainLabel($("#refresh"));
  loadRecovery();
  loadTranscode();
  range = rangePicker(() => load(), { live: true });
  $("#range-row").append(range.element);
  makeCharts();
  config = await api("/api/config").catch(() => null);
  $("#refresh").addEventListener("click", async () => { await Promise.all([load(), loadJellyfin(true)]); announce("Checked again."); });
  load();
  loadJellyfin();
  loadJobs();
  loadBackups();
});
