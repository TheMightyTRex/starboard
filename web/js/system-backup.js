// Settings, Keep it healthy, Backups (Restore joined it in DASH-780): the whole server (the server's own backup job), then Starboard's settings (download,
// and the copies Starboard saved). Restoring them is the wizard on Settings, Updates, Restore (drawRestoreWizard), which
// Restore from a file and Restore this copy link to.

// Logs and feedback left this page for its own (DASH-780): an older link to one of its parts opens it there.
const toLogs = () => { if (["#logs", "#delete-logs", "#testing", "#logs-now", "#feedback-list"].includes(location.hash) && location.pathname === "/settings-general-backup.html") location.replace(`/settings-logs.html${location.hash}`); };
toLogs();
addEventListener("hashchange", toLogs);

let serverTimer = null;
let server = null;

// Small helpers ------------------------------------------------------------


// Runs fn when the tab holding node is open (at once when it is, or when the page has no tabs). A tab that is not open
// makes no request and keeps no timer, so each load below, and each look again while a job runs, goes through this.
function whenOpen(node, fn) {
  if (typeof whenTopicOpen === "function") whenTopicOpen(node, fn); else fn();
}

function facts(pairs) {
  return el("dl", { class: "facts" }, pairs.filter(([, v]) => v !== null && v !== undefined && v !== "").flatMap(([k, v]) => [el("dt", { text: k }), el("dd", {}, v)]));
}

function when(seconds) { return formatDate(seconds * 1000, true); }

function took(start, end) {
  if (!start || !end || end < start) return "";
  const minutes = Math.round((end - start) / 60);
  return minutes < 1 ? "under a minute" : `${minutes} ${minutes === 1 ? "minute" : "minutes"}`;
}

// Asks for the password in the dialog that confirms the action. A wrong password opens the dialog again with
// the error under the field. Resolves with what run() returned, or null when cancelled.
async function withPassword({ title, message, confirm, danger = false, run }) {
  let error = "";
  for (;;) {
    const input = passwordInput("confirm-password");
    const errorNode = errorWords(el("span", { class: "field-error", id: "confirm-password-error" }), error);
    errorNode.hidden = !error;
    if (error) { input.setAttribute("aria-invalid", "true"); input.setAttribute("aria-describedby", errorNode.id); }
    const asked = confirmDialog({ title, message, confirm, danger, fields: [passwordField(input, { after: errorNode })] });
    input.focus();
    if (!(await asked)) return null;
    try {
      return await run(input.value);
    } catch (e) {
      if (e.status === 401) { error = "That password is not right. Check Caps Lock and try again."; continue; }
      if (e.status === 429) { error = e.message; continue; }
      showSettingsMessage("danger", "That did not work", e.message);
      return null;
    }
  }
}

function showSettingsMessage(tone, title, text) {
  $("#settings-message").replaceChildren(tone ? notice(tone, title, text) : "");
}

// The whole server --------------------------------------------------------------

const STATUS_WORDS = { running: STATUS.backingUp, waiting: STATUS.waiting, done: STATUS.done, failed: STATUS.failed };

function runTime(s) { return s.finished ? when(s.finished) : s.started ? when(s.started) : "Waiting to start"; }

function openRun(opener) {
  const s = server?.status;
  if (!s) return;
  const [label, tone] = STATUS_WORDS[s.status] || [s.status, "info"];
  const message = {
    done: ["success", "The backup finished", s.summary || ""],
    failed: ["danger", "The backup failed", s.summary || `The job stopped with exit code ${s.exit ?? "unknown"}. The server's backup log says why.`],
    running: ["info", "Backing up now", "This page checks again every 5 seconds."],
    waiting: ["info", "Starting", "The server picks up the request within a minute."],
  }[s.status] || ["info", label, s.summary || ""];
  sidePanel({
    title: `Server backup, ${runTime(s)}`, opener,
    body: [
      notice(...message),
      facts([
        ["Status", chip(label, tone)],
        ["Started", s.started ? when(s.started) : "Not yet"],
        ["Finished", s.finished ? when(s.finished) : (s.status === "done" || s.status === "failed" ? "Not recorded" : "Not yet")],
        ["Took", took(s.started, s.finished)],
        ["Rebuild prompt", s.with_prompt ? "Included, and saved next to the backup" : "Not included"],
        ["Result", s.status === "done" || s.status === "failed" ? (s.summary || "No summary") : ""],
      ]),
      s.unreadable?.length ? notice("warning", `${s.unreadable.length} ${s.unreadable.length === 1 ? "thing" : "things"} could not be read`, s.unreadable.join(", ")) : null,
      s.included?.length ? el("details", { class: "disclosure" }, el("summary", { text: `What went in (${s.included.length})` }),
        el("div", { class: "disclosure__body" }, el("ul", {}, s.included.map((x) => el("li", {}, el("code", { text: x })))))) : null,
      s.runs?.length ? el("section", { class: "stack-2", "aria-labelledby": "earlier-runs" }, el("h3", { id: "earlier-runs", text: "Earlier runs" }),
        el("ul", { class: "rows" }, s.runs.map((r) => el("li", { class: "row row--no-lead" },
          el("div", { class: "row__text" }, el("div", { class: "row__title", text: runTime(r) }), el("div", { class: "row__meta", text: r.summary || "" })),
          el("div", { class: "row__side" }, chip(...(STATUS_WORDS[r.status] || [r.status || "Unknown", "muted"]))))))) : null,
      s.runs?.length ? null : el("p", { class: "small muted", text: "The server's job reports its last run only. The files it made are listed under it on the page." }),
    ].filter(Boolean),
  });
}

async function downloadServerFile(f) {
  const r = await withPassword({
    title: `Download ${f.name}?`,
    message: `${formatBytes(f.size)}. A server backup can hold API keys and private files. Keep it somewhere private.`,
    confirm: "Download",
    run: (password) => api("/api/backup/server/link", { method: "POST", body: { password, name: f.name } }),
  });
  if (!r) return;
  const link = el("a", { href: r.url, download: f.name });
  document.body.append(link);
  link.click();
  link.remove();
}

function openFile(f, opener) {
  const prompt = /\.md$/i.test(f.name);
  const save = el("button", { type: "button", class: "btn" }, icon("download"), "Download");
  save.addEventListener("click", () => downloadServerFile(f));
  sidePanel({
    foot: [save],
    title: prompt ? "Rebuild prompt" : `Server backup, ${when(f.modified)}`, opener,
    body: [
      facts([
        ["File", el("code", { text: f.name })],
        ["Saved", when(f.modified)],
        ["Size", el("span", { class: "numeric", text: formatBytes(f.size) })],
        ["Kind", prompt ? "Steps an AI assistant with a shell can follow to rebuild the server" : "Backup archive"],
      ]),
      notice("info", prompt ? "Use it on the server" : "Restore it on the server",
        prompt
          ? "Open it from the backup folder on the server, or from your copy of the backup, and give it to the assistant."
          : "Starboard cannot restore the whole server itself. Follow REBUILD-PROMPT.md, or the help article Back up the whole server."),
    ],
  });
}

function serverRow(title, meta, side, onOpen, key, iconName = "archive") {
  return el("li", { class: "row row--opens", "data-key": key },
    el("span", { class: "app-icon", "aria-hidden": "true" }, icon(iconName, 20)),
    el("div", { class: "row__text" },
      el("div", { class: "row__title" }, el("button", { type: "button", onclick: (e) => onOpen(e.currentTarget) }, title)),
      el("div", { class: "row__meta", text: meta })),
    el("div", { class: "row__side" }, side));
}

async function loadServer() {
  try { server = await api("/api/backup/server"); } catch (e) { $("#server-body").replaceChildren(notice("danger", "Could not read the server backups", e.message)); return; }
  const box = $("#server-body");
  box.removeAttribute("aria-busy");
  const s = server.status;
  const busy = s && (s.status === "running" || s.status === "waiting");
  if (!server.configured) {
    // Full without media covers a server Starboard set up; this part is only for a job of the server's own.
    box.closest("section").hidden = true;
    return;
  }
  const focusKey = box.contains(document.activeElement) ? document.activeElement.closest("[data-key]")?.dataset.key : null;
  const prompt = el("input", { type: "checkbox", role: "switch", id: "with-prompt", checked: localPrompt() });
  prompt.addEventListener("change", () => { try { localStorage.setItem("starboard.backup.prompt", prompt.checked ? "1" : "0"); } catch { /* fine */ } });
  const run = el("button", { type: "button", class: "btn", id: "server-run", disabled: busy }, icon("play"), busy ? "Backing up now" : "Back up the server now");
  run.addEventListener("click", async () => {
    try {
      await api("/api/backup/server", { method: "POST", body: { with_prompt: prompt.checked } });
      announce("Server backup started");
      await loadServer();
      $("#server-run")?.focus();
    } catch (e) { problem(e.message); }
  });
  const rows = [];
  if (s && s.status) {
    const [label, tone] = STATUS_WORDS[s.status] || [s.status, "info"];
    rows.push(serverRow(`Last backup, ${runTime(s)}`, [took(s.started, s.finished), s.with_prompt ? "with rebuild prompt" : null, s.status === "done" ? s.summary : null].filter(Boolean).join(" · ") || label,
      chip(label, tone), openRun, "run"));
  }
  for (const f of server.files) {
    rows.push(serverRow(when(f.modified), `${f.name} · ${formatBytes(f.size)}`, null, (opener) => openFile(f, opener), `file:${f.name}`, /\.md$/i.test(f.name) ? "file-text" : "archive"));
  }
  const archives = server.files.filter((f) => !/\.md$/i.test(f.name)).length;
  box.replaceChildren(
    el("div", { class: "backup-run" },
      el("label", { class: "switch" }, el("span", { class: "check__text" }, el("strong", { text: "Include a rebuild prompt" }),
        el("span", { class: "check__hint", text: "Adds REBUILD-PROMPT.md: steps an AI assistant with a shell can follow to rebuild the server from this backup." })), prompt),
      server.can_run ? run : el("p", { class: "small muted", text: "Starboard can list the backups here but cannot start one. Run the backup job on the server." })),
    rows.length ? el("ul", { class: "rows", "aria-label": "Server backups, newest first" }, rows) : el("p", { class: "muted", text: "No backup has run yet." }),
    archives ? notice("warning", "Keep a copy somewhere else", `${archives === 1 ? "The backup is" : `All ${archives} backups are`} on the server. If its disk fails, ${archives === 1 ? "it goes" : "they go"} with it. Copy the newest one to another disk or computer.`) : "");
  if (focusKey) [...box.querySelectorAll("[data-key]")].find((n) => n.dataset.key === focusKey)?.querySelector("button")?.focus();

  // While a backup runs, look again every 5 seconds.
  clearTimeout(serverTimer);
  if (busy) serverTimer = setTimeout(() => whenVisible(() => whenOpen(box, loadServer)), 5000);
}

function localPrompt() {
  try { return localStorage.getItem("starboard.backup.prompt") !== "0"; } catch { return true; }
}

// Starboard's settings ------------------------------------------------------------

function saveFile(data) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
  const link = el("a", { href: URL.createObjectURL(blob), download: `starboard-settings-${new Date().toISOString().slice(0, 10)}.json` });
  document.body.append(link);
  link.click();
  setTimeout(() => { URL.revokeObjectURL(link.href); link.remove(); }, 1000);
}

async function download() {
  showSettingsMessage(null);
  const data = await withPassword({
    title: "Download a backup of Starboard's settings",
    message: "The file holds your apps' API keys. Keep it somewhere private.",
    confirm: "Download",
    run: (password) => api("/api/backup/settings", { method: "POST", body: { password } }),
  });
  if (!data) return;
  saveFile(data);
  toast(`Backup downloaded: ${data.services.length} apps`);
}

const KEPT = "Starboard saves a copy of the current ones first, so you can go back. Your password and sign-ins stay as they are.";

// Restore your settings (DASH-630): the shared wizard (the part wizard-steps, docs/WIZARD.md sections 10 and 15) on
// Settings, Updates, Restore. Where from (a copy Starboard saved, or a file), which one, then Check your answers with what
// it holds, what is kept and the password; nothing is written before Restore this copy. The browser's Back goes step to
// step. Backup/Logs links here: ?copy=NAME chooses that copy, ?from=file the file.
function restoreCard(name, value, title, line, { checked = false, disabled = false, label = title } = {}) {
  const input = el("input", { type: "radio", name, value, "data-label": label, checked, disabled });
  return el("label", { class: "option-card" }, input, el("strong", { text: title }), el("small", { text: line }));
}

async function drawRestoreWizard(holder) {
  let items = [];
  try { ({ items } = await api("/api/backup/saved")); } catch (e) { holder.replaceChildren(notice("danger", "Could not list the saved copies", e.message)); return; }
  const asked = new URLSearchParams(location.search);
  const wanted = items.find((i) => i.name === asked.get("copy"));
  const from = asked.get("from") === "file" || !items.length ? "file" : "saved";
  const finishWords = { saved: "Restore this copy", file: "Restore this file" };
  const password = passwordInput("restore-pw");
  let file = null;      // the chosen file, read and checked: { name, backup }
  let built = "";       // what the Which one step holds now
  const sFrom = el("section", { class: "wizard__step", id: "restore-step-from", "data-step": "from", "data-title": "Restore from", "data-required": "", "data-error": "Choose where the settings come from" },
    el("h3", { class: "wizard__q", text: "Where are the settings you want back?" }),
    el("fieldset", { class: "option-cards" }, el("legend", { class: "visually-hidden", text: "Where the settings come from" }),
      restoreCard("restore-from", "saved", "A copy Starboard saved", items.length ? `Made before each update and each restore. ${items.length} ${items.length === 1 ? "copy is" : "copies are"} kept.` : "There are no saved copies yet.",
        { checked: from === "saved", disabled: !items.length }),
      restoreCard("restore-from", "file", "A file you downloaded", "Made with Download a backup, on Settings, General, Backup/Logs.", { checked: from === "file" })));
  const sWhich = el("section", { class: "wizard__step", id: "restore-step-which", "data-step": "which", "data-title": "Which one", "data-required": "" },
    el("h3", { class: "wizard__q", text: "Which copy should come back?" }), el("div", { class: "stack-3", id: "restore-which" }));
  const holds = el("div", { class: "stack-2", id: "restore-holds", "aria-live": "polite" });
  const check = el("section", { class: "wizard__step wizard__check", id: "restore-step-check", "data-step": "check" },
    el("h3", { class: "wizard__q", text: "Check your answers" }), holds,
    passwordField(password, { hint: "Starboard asks again, because this replaces your settings." }));
  const progress = el("div", { class: "meter wizard-progress" }, el("div", { class: "meter__label" }, el("span", { class: "wizard__count" }), el("span", { class: "numeric" })),
    SharedComponents.progress({ label: "Progress" }));
  const stepList = el("ol", { class: "steps", "aria-label": "Steps" }, ["Restore from", "Which one", "Check your answers"].map((t) => el("li", {}, t, el("span", { class: "visually-hidden" }))));
  const foot = el("div", { class: "wizard__foot" },
    el("button", { class: "btn btn--primary", type: "button", "data-wizard-act": "next", text: "Continue" }),
    el("button", { class: "btn", type: "button", "data-wizard-act": "back", hidden: true, text: "Back" }),
    el("button", { class: "btn btn--primary", type: "button", "data-wizard-act": "finish", id: "restore-go", hidden: true, text: finishWords[from] }));
  const box = el("div", { class: "wizard", "data-wizard": "restore-settings", "data-mode": "new", "data-finish": finishWords[from], "data-review": "Check your answers" },
    progress, stepList, sFrom, sWhich, check, foot);
  holder.replaceChildren(el("div", { class: "panel stack-3" },
    el("p", { class: "muted", text: "Two questions, then you check them. Starboard changes nothing until the last button." }), box));

  const source = () => box.querySelector("input[name=restore-from]:checked")?.value || "file";
  box.querySelectorAll("input[name=restore-from]").forEach((r) => r.addEventListener("change", () => { box.dataset.finish = finishWords[source()]; }));
  // The Which one step holds the saved copies or the file field, for the answer to Restore from.
  const buildWhich = () => {
    const src = source();
    if (built === src) return;
    built = src;
    const q = sWhich.querySelector(".wizard__q");
    const body = $("#restore-which");
    if (src === "saved") {
      q.textContent = "Which copy should come back?";
      sWhich.dataset.title = "Which copy";
      sWhich.dataset.error = "Choose a copy";
      body.replaceChildren(el("fieldset", { class: "option-cards" }, el("legend", { class: "visually-hidden", text: "Saved copies, newest first" }),
        items.map((item, n) => restoreCard("restore-copy", item.name, when(item.saved),
          [item.reason, item.version ? `Starboard ${item.version}` : null, formatBytes(item.size)].filter(Boolean).join(", "),
          { checked: wanted ? item === wanted : n === 0, label: `The copy from ${when(item.saved)}` }))));
    } else {
      q.textContent = "Which file should come back?";
      sWhich.dataset.title = "Which file";
      sWhich.dataset.error = "Choose the file";
      file = null;
      const pick = el("input", { type: "file", class: "input", id: "restore-file-pick", accept: ".json,application/json", "aria-describedby": "restore-file-pick-hint" });
      pick.addEventListener("change", () => { pick.dataset.label = pick.files[0]?.name || ""; file = null; });
      body.replaceChildren(el("div", { class: "field" }, el("label", { for: pick.id, text: "Backup file" }),
        el("span", { class: "hint", id: "restore-file-pick-hint", text: "The .json file you downloaded. Starboard reads it here and checks it before anything changes." }), pick));
    }
  };
  buildWhich();
  const backTo = (step, field, message) => {
    box.querySelector(`.wizard-summary--check a[href="#${step.id}"]`)?.click();
    if (message) setTimeout(() => SharedComponents.showErrors(step, [{ field, message }]), 0);
  };
  // Read and check the file before the answers are shown: a file that is not a Starboard backup sends the person back.
  const readFile = async () => {
    const f = $("#restore-file-pick")?.files[0];
    if (!f) return "Choose the file";
    if (f.size > 2 * 1024 * 1024) return "That file is too large to be a Starboard backup. Choose the file you downloaded with Download a backup";
    let backup = null;
    try { backup = JSON.parse(await f.text()); } catch { backup = null; }
    if (!backup || backup.format !== "starboard-settings") return "That file is not a Starboard backup. Choose a file you downloaded with Download a backup";
    file = { name: f.name, backup };
    return "";
  };
  box.addEventListener("wizard-step", async (e) => {
    if (e.detail.step === "which") { buildWhich(); return; }
    if (e.detail.step !== "check") return;
    holds.replaceChildren();
    if (built !== source()) { buildWhich(); setTimeout(() => backTo(sWhich), 0); return; }
    if (source() === "file") {
      const wrong = await readFile();
      if (wrong) { setTimeout(() => backTo(sWhich, "restore-file-pick", wrong), 0); return; }
      const apps = Array.isArray(file.backup.services) ? file.backup.services.length : 0;
      const made = file.backup.created ? formatDate(file.backup.created, true) : null;
      holds.replaceChildren(el("h4", { text: "What happens" }), el("p", { text: `Your apps, categories and settings are replaced with the ones in ${file.name}${made ? `, made ${made}` : ""}, which has ${apps} ${apps === 1 ? "app" : "apps"}.` }), el("p", { text: KEPT }));
      return;
    }
    const name = box.querySelector("input[name=restore-copy]:checked")?.value;
    const item = items.find((i) => i.name === name);
    if (!item) return;
    holds.replaceChildren(el("h4", { text: "What happens" }), el("p", { text: `Your apps, categories and settings are replaced with the ones in the copy from ${when(item.saved)}.` }), el("p", { text: KEPT }),
      el("p", { class: "small muted", text: "Reading what it holds…" }));
    try {
      const d = await api(`/api/backup/saved?name=${encodeURIComponent(item.name)}`);
      holds.lastChild.replaceWith(facts([["Apps", el("span", { class: "numeric", text: String(d.apps) })], ["Categories", d.categories.join(", ") || "None"]]));
    } catch (err) { holds.lastChild.textContent = `Could not read what it holds: ${err.message}`; }
  });
  box.addEventListener("wizard-finish", async () => {
    SharedComponents.clearErrors(check);
    if (!password.value) { SharedComponents.showErrors(check, [{ field: "restore-pw", message: NEED_PASSWORD }]); return; }
    const go = $("#restore-go");
    go.disabled = true;
    const src = source();
    const item = items.find((i) => i.name === box.querySelector("input[name=restore-copy]:checked")?.value);
    try {
      const r = src === "file"
        ? await api("/api/backup/restore", { method: "POST", body: { password: password.value, backup: file.backup } })
        : await api("/api/backup/restore-saved", { method: "POST", body: { password: password.value, name: item.name } });
      password.value = "";
      const head = el("h3", { id: "restore-done-h", tabindex: "-1", text: "Settings restored" });
      holder.replaceChildren(el("section", { class: "panel stack-3", "aria-labelledby": "restore-done-h" }, head,
        notice("success", "Your settings are back", `${r.apps} ${r.apps === 1 ? "app" : "apps"} from ${src === "file" ? file.name : `the copy of ${when(item.saved)}`}. The settings from before are saved as a new copy.`),
        el("div", { class: "actions" }, el("a", { class: "btn btn--primary", href: "/", text: "Go to the dashboard" }))));
      head.focus();
    } catch (err) {
      go.disabled = false;
      if (err.status === 401 || err.status === 429) SharedComponents.showErrors(check, [{ field: "restore-pw", message: err.status === 401 ? "That password is not right. Check Caps Lock and try again." : err.message }]);
      else SharedComponents.showErrors(check, [{ field: "restore-pw", message: `Nothing was restored: ${err.message}` }]);
    }
  });
  SharedComponents.setupWizards(holder);
  // The shared wizard puts focus on its first question when it opens; a page that has only just loaded keeps focus where it was.
  if (holder.contains(document.activeElement)) document.activeElement.blur();
}

function openSaved(item, opener) {
  const restore = el("a", { class: "btn btn--danger", href: `/settings-general-backup.html?copy=${encodeURIComponent(item.name)}#rs-copies-h` }, icon("archive-restore"), "Restore this copy");
  const save = el("button", { type: "button", class: "btn" }, icon("download"), "Download");
  const holds = el("div", { "aria-live": "polite" }, el("p", { class: "small muted", text: "Reading what it holds…" }));
  sidePanel({
    title: `Saved copy, ${when(item.saved)}`, opener,
    body: [
      facts([["Made", when(item.saved)], ["Why", item.reason], ["Size", el("span", { class: "numeric", text: formatBytes(item.size) })], ["File", el("code", { text: item.name })]]),
      holds,
      el("p", { class: "small muted", text: "Restoring it replaces your apps, categories and settings. Your password and sign-ins stay as they are." }),
    ],
    foot: [save, restore],
  });
  save.addEventListener("click", async () => {
    const data = await withPassword({
      title: "Download this saved copy",
      message: "The file holds your apps' API keys. Keep it somewhere private.",
      confirm: "Download",
      run: (password) => api("/api/backup/saved/download", { method: "POST", body: { password, name: item.name } }),
    });
    if (data) { saveFile(data); toast(`Saved copy downloaded: ${data.services.length} apps`); }
  });
  api(`/api/backup/saved?name=${encodeURIComponent(item.name)}`).then((d) => holds.replaceChildren(...[
    facts([["Apps", el("span", { class: "numeric", text: String(d.apps) })], ["Categories", d.categories.join(", ") || "None"]]),
    d.app_names.length ? el("p", { class: "small", text: d.app_names.join(", ") }) : null,
  ].filter(Boolean))).catch((e) => holds.replaceChildren(el("p", { class: "small muted", text: `Could not read it: ${e.message}` })));
}

async function loadSaved() {
  let items = [];
  try { ({ items } = await api("/api/backup/saved")); } catch (e) { $("#saved").replaceChildren(el("li", {}, notice("danger", "Could not list the saved copies", e.message))); return; }
  $("#saved").replaceChildren(...(items.length ? items.map((item) => el("li", { class: "row row--opens", "data-key": item.name },
    el("span", { class: "app-icon", "aria-hidden": "true" }, icon("history", 20)),
    el("div", { class: "row__text" },
      el("div", { class: "row__title" }, el("button", { type: "button", onclick: (e) => openSaved(item, e.currentTarget) }, when(item.saved))),
      el("div", { class: "row__meta", text: [item.reason, item.version ? `Starboard ${item.version}` : null, formatBytes(item.size)].filter(Boolean).join(" · ") })),
    el("div", { class: "row__side" },
      el("button", { type: "button", class: "btn btn--quiet btn--compact", onclick: (e) => openSaved(item, e.currentTarget) }, "Open",
        el("span", { class: "visually-hidden", text: ` the copy from ${when(item.saved)}` })))))
    : [el("li", {}, emptyState("No saved copies yet", "Starboard makes one before every restore and before an update changes the settings. To bring back a copy from elsewhere, use Restore from a file."))]));
}


// Full without media (DASH-260) ----------------------------------------------------------------------------------

function sizeWords(n) { return n == null ? "not measured" : formatBytes(n); }

async function loadFull() {
  const body = $("#full-body");
  let f;
  try { f = await api("/api/backup/full"); } catch (e) { body.replaceChildren(notice("danger", "Could not read the full backups", e.message)); return; }
  body.removeAttribute("aria-busy");
  if (!f.installed || !f.docker || f.cannot) {
    body.replaceChildren(notice("info", f.cannot ? "This Starboard cannot make full backups yet" : "Full backups are for servers Starboard set up",
      f.cannot || (!f.docker ? "Starboard needs Docker access to copy the apps' settings." : "Install apps writes the apps' folders that a full backup copies; Settings only still works.")));
    return;
  }
  const folder = locationPicker({ id: "full-folder", label: "Where the copies go", app: "host", setting: "backups", value: f.status.target || f.folder,
    hint: `On another disk than the system disk, so a copy outlives it. Starboard keeps the newest ${f.keep || 5} here.` });
  const disk = el("div", { id: "full-disk", "aria-live": "polite" });
  const pictures = el("input", { type: "checkbox", role: "switch", id: "full-pictures", "aria-labelledby": "full-pictures-l", "aria-describedby": "full-pictures-h", checked: !!f.status.pictures });
  const hint = el("span", { class: "setting__hint", id: "full-pictures-h", text: "Station logos you uploaded and Audiobookshelf's covers. Artwork the apps fetched comes back by itself and is never in it." });
  const measure = el("button", { type: "button", class: "btn btn--quiet btn--compact" }, "Work out the size");
  const sizes = el("p", { class: "small", "aria-live": "polite" });
  measure.addEventListener("click", async () => {
    measure.disabled = true;
    sizes.textContent = "Measuring the apps' settings folder…";
    try {
      const s = await api("/api/backup/full/sizes");
      const without = (s.apps?.without_pictures || 0) + s.starboard.starboard - s.starboard.starboard_pictures;
      const withPics = (s.apps?.with_pictures || 0) + s.starboard.starboard;
      sizes.textContent = `About ${formatBytes(without)} before it is compressed, ${formatBytes(withPics)} with your pictures. Databases shrink to about a third.`;
    } catch (e) { sizes.textContent = e.message; }
    finally { measure.disabled = false; }
  });
  const make = el("button", { type: "button", class: "btn btn--primary" }, icon("archive"), "Make a full backup");
  make.addEventListener("click", () => openMakeFull(folder.input.value.trim(), pictures.checked, make));
  const state = el("div", { "aria-live": "polite" });
  const restoreState = el("div", { id: "full-restore-state", "aria-live": "polite" });
  const list = el("ul", { class: "rows", id: "full-list", "aria-label": "Full backups in the folder, newest first" });
  body.replaceChildren(
    folder.node, disk,
    el("ul", { class: "settings-rows" }, el("li", { class: "setting" },
      el("div", { class: "setting__text" }, el("span", { class: "setting__label", id: "full-pictures-l", text: "Pictures you added" }), hint),
      el("div", { class: "setting__control" }, el("label", { class: "switch" }, pictures)))),
    el("div", { class: "actions" }, measure), sizes,
    el("div", { class: "actions" }, make), state,
    el("h3", { text: "Full backups in the folder" }),
    el("p", { class: "small muted", text: "Checked means Starboard read the copy back after writing it: its size, its start and its last part." }),
    restoreState, list,
    el("p", { class: "small muted", text: "Restore puts one back on this server. For a new server, install Starboard there and choose Restore a backup in the set-up. Each app stops for a moment while its own folder is copied." }));
  const showState = (s) => {
    if (s.state === "running") state.replaceChildren(notice("info", "Making a full backup", `${s.step || "Starting"}. You can leave this page.`));
    else if (s.state === "failed") state.replaceChildren(notice("danger", "The full backup did not finish", s.error));
    else if (s.state === "done") state.replaceChildren(notice("success", `Made ${formatDate(s.finished * 1000, true)}`, `${formatBytes(s.size)} in ${s.file}.`));
    else state.replaceChildren();
    making = s.state === "running";
    make.disabled = making || restoring;
  };
  // Restore on this server (DASH-387): what it is doing now, then how it ended, in words in a polite live region.
  const showRestore = (r) => {
    restoring = r.state === "running";
    make.disabled = making || restoring;
    const made = r.created ? formatDate(r.created, true) : "";
    if (r.state === "running") restoreState.replaceChildren(notice("info", `Restoring the full backup${made ? ` from ${made}` : ""}`, `${r.step || "Starting"}. Your apps stop while this happens and start again by themselves. You can leave this page.`));
    else if (r.state === "failed") restoreState.replaceChildren(notice("danger", "The restore did not finish", `${r.error}${r.safety ? ` The full backup of how things were is ${r.safety}.` : ""}`));
    else if (r.state === "done") {
      const n = (r.apps || []).length;
      restoreState.replaceChildren(notice("success", `Restored the full backup${made ? ` from ${made}` : ""}`,
        `Finished ${formatDate(r.finished * 1000, true)}. The settings of ${n} ${n === 1 ? "app" : "apps"} are back and the apps are running again. How things were before is in the list, as ${String(r.safety || "").split("/").pop()}.`));
    } else restoreState.replaceChildren();
  };
  // Which disk the folder is on (DASH-260): said plainly, and a warning when it is the system disk.
  const showDisk = (d) => {
    if (!d) { disk.replaceChildren(); return; }
    if (!d.system) { disk.replaceChildren(el("p", { class: "small", text: `On ${d.name} (${d.mount}), not the system disk.` })); return; }
    disk.replaceChildren(d.others
      ? notice("warning", "This folder is on the system disk", `If that disk fails, the backups go with it. Choose a folder on ${d.others === 1 ? "the other disk" : `one of the other ${d.others} disks`}, such as one under /mnt.`)
      : notice("warning", "This computer has only the system disk", "If it fails, the backups go with it. Copy each new backup to a USB disk or another computer."));
  };
  const showList = async () => {
    try {
      const r = await api(`/api/backup/full/found?folder=${encodeURIComponent(folder.input.value.trim())}`);
      showDisk(r.disk);
      // Drawn again when a backup or a restore ends: focus stays on the row it was on.
      const focusKey = list.contains(document.activeElement) ? document.activeElement.closest("[data-key]")?.dataset.key : null;
      list.replaceChildren(...(r.found.length ? r.found.map((b) => {
        const made = formatDate(b.created, true);
        const restore = el("button", { type: "button", class: "btn btn--danger btn--compact" }, icon("archive-restore"), "Restore",
          el("span", { class: "visually-hidden", text: ` the full backup from ${made}` }));
        restore.addEventListener("click", () => restoreFull(b, restore, showRestore));
        return el("li", { class: "row row--no-lead", "data-key": b.name },
          el("div", {}, el("div", { class: "row__title", text: made }),
            el("div", { class: "row__meta", text: [formatBytes(b.size), `${b.apps.length} apps`, b.version ? `Starboard ${b.version}` : ""].filter(Boolean).join(" · ") })),
          el("div", { class: "row__side" }, b.checked ? chip("Checked", "success", "circle-check") : null,
            chip(b.pictures ? "With your pictures" : "Without pictures", "muted"), restore));
      }) : [el("li", {}, emptyState("No full backups here yet", "Make one, and it appears here."))]));
      if (focusKey) [...list.querySelectorAll("[data-key]")].find((n) => n.dataset.key === focusKey)?.querySelector("button")?.focus();
    } catch (e) { list.replaceChildren(el("li", {}, notice("danger", "Could not read the folder", e.message))); }
  };
  let making = false, restoring = false;
  showState(f.status);
  showRestore(f.restore || { state: "none" });
  showList();
  folder.input.addEventListener("change", showList);
  let was = f.status.state;
  const poll = setInterval(async () => {
    if (!document.body.contains(state)) { clearInterval(poll); return; }
    if (!making && !restoring) return;
    if (document.hidden) return;  // a hidden tab waits (DASH-694)
    if (state.closest(".topic-off")) return;  // another tab is open: nothing is asked until this one is
    try {
      const now = await api("/api/backup/full");
      const wasRestoring = restoring;
      showState(now.status);
      showRestore(now.restore || { state: "none" });
      if ((was === "running" && now.status.state !== "running") || (wasRestoring && !restoring)) showList();
      was = now.status.state;
    } catch { /* try again next time */ }
  }, 3000);
  document.addEventListener("full-backup-started", () => { make.disabled = true; was = "running"; showState({ state: "running" }); });
}

// Restore a full backup on this server (DASH-387). A danger dialog that says what is replaced and what is made first,
// and asks for both passwords: the backup's own, which opens it, and Starboard's. A wrong one opens the dialog again
// with the error under its field. Nothing is changed until both are right.
async function restoreFull(b, opener, showRestore) {
  const made = formatDate(b.created, true);
  const apps = b.apps.length;
  const errors = { backup: "", mine: "" };
  for (;;) {
    const field = (key, id, label, hint, autocomplete) => {
      const input = el("input", { class: "input", id, type: "password", autocomplete, required: true });
      const error = errorWords(el("span", { class: "field-error", id: `${id}-error` }), errors[key]);
      error.hidden = !errors[key];
      input.setAttribute("aria-describedby", [hint ? `${id}-hint` : "", errors[key] ? error.id : ""].filter(Boolean).join(" "));
      if (errors[key]) input.setAttribute("aria-invalid", "true");
      return { input, node: el("div", { class: "field" }, el("label", { for: id, text: label }), hint ? el("span", { class: "hint", id: `${id}-hint`, text: hint }) : null, input, error) };
    };
    const backup = field("backup", "restore-full-pw", "The backup's password", "The one chosen when this backup was made.", "off");
    const mine = field("mine", "restore-full-mine", "Your Starboard password", "", "current-password");
    const asked = confirmDialog({
      title: `Restore the full backup from ${made}?`,
      message: [
        el("p", { text: `Starboard, its plug-ins and the settings and database of ${apps} ${apps === 1 ? "app" : "apps"}${apps ? ` (${b.apps.join(", ")})` : ""} go back to how they were then. What changed since is replaced. Your media is not touched.` }),
        el("p", { text: "Starboard first makes a full backup of how things are now, in the same folder and with the same backup password. With it, you can go back. Your apps stop while this happens and start again afterwards. Your Starboard password and sign-ins stay as they are." })],
      confirm: "Restore this backup", danger: true, fields: [backup.node, mine.node] });
    (errors.mine && !errors.backup ? mine : backup).input.focus();
    if (!(await asked)) return;
    errors.backup = errors.mine = "";
    try {
      const r = await api("/api/backup/full/restore-here", { method: "POST", body: { file: b.path, backup_password: backup.input.value, password: mine.input.value } });
      showRestore(r.status);
      announce(`Restoring the full backup from ${made}`);
      return;
    } catch (e) {
      if (e.status === 401) { errors.mine = "That password is not right. Check Caps Lock and try again."; continue; }
      if (e.status === 429) { errors.mine = e.message; continue; }
      if (/password/i.test(e.message)) { errors.backup = e.message; continue; }
      showRestore({ state: "failed", error: `${e.message}. Nothing was changed.` });
      if (opener.isConnected) opener.focus();
      return;
    }
  }
}

function openMakeFull(folder, pictures, opener) {
  const pw1 = el("input", { class: "input", id: "full-pw-1", type: "password", autocomplete: "new-password", minlength: "10" });
  const pw2 = el("input", { class: "input", id: "full-pw-2", type: "password", autocomplete: "new-password" });
  const mine = el("input", { class: "input", id: "full-mine", type: "password", autocomplete: "current-password" });
  const field = (label, input, hint) => el("div", { class: "field" }, el("label", { for: input.id, text: label }),
    hint ? el("span", { class: "hint", id: `${input.id}-hint`, text: hint }) : null, input, el("span", { class: "field-error", id: `${input.id}-error`, hidden: true }));
  if (pw1) pw1.setAttribute("aria-describedby", "full-pw-1-hint");
  const go = el("button", { type: "submit", class: "btn btn--primary", form: "full-form", text: "Make it" });
  const cancel = el("button", { type: "button", class: "btn", text: "Cancel" });
  const form = el("form", { class: "form-stack", id: "full-form", novalidate: true },
    el("p", { text: `Into ${folder}, ${pictures ? "with" : "without"} the pictures you added.` }),
    field("A password for the backup", pw1, "At least 10 characters. Write it down: without it, nobody can open the backup, Starboard included."),
    field("The same password again", pw2), field("Your Starboard password", mine));
  const panel = sidePanel({ title: "Make a full backup", opener, body: [form], foot: [go, cancel] });
  cancel.addEventListener("click", () => panel.close());
  const say = (input, text) => { const e = $(`#${input.id}-error`); e.textContent = text; e.hidden = !text; input.setAttribute("aria-invalid", text ? "true" : "false"); if (text) input.focus(); };
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    [pw1, pw2, mine].forEach((i) => say(i, ""));
    if (pw1.value.length < 10) { say(pw1, "Use at least 10 characters"); return; }
    if (pw1.value !== pw2.value) { say(pw2, "The two passwords are not the same"); return; }
    go.disabled = true;
    try {
      await api("/api/backup/full", { method: "POST", body: { password: mine.value, backup_password: pw1.value, folder, pictures } });
      panel.close();
      document.dispatchEvent(new Event("full-backup-started"));
    } catch (err) { say(/password/i.test(err.message) && /not right|attempts/i.test(err.message) ? mine : pw1, err.message); }
    finally { go.disabled = false; }
  });
  pw1.focus();
}

// When backups are made (DASH-17) ---------------------------------------------------------------------------------
// Settings pattern 3: five choice cards, from least to most often that apply at once, with the saved note under them. Then one status line: when
// the next one is, and what it makes, with at most one button.

const SCHEDULES = [
  ["off", "Off", "Starboard makes no backup by itself."],
  ["manual", "Manual", "You make each backup on this page. Starboard reminds you when the newest is more than 30 days old."],
  ["monthly", "Monthly", "On the 1st of each month at 03:00. The newest 6 are kept."],
  ["weekly", "Weekly", "Every Sunday at 03:00. The newest 4 are kept."],
  ["nightly", "Nightly", "Every night at 03:00. The newest 7 are kept."],
];

async function loadSchedule(focusAfter) {
  const body = $("#schedule-body");
  let s, full = null;
  try {
    [s, full] = await Promise.all([api("/api/backup/schedule"), api("/api/backup/full").catch(() => null)]);
  } catch (e) { body.replaceChildren(notice("danger", "Could not read when backups are made", e.message)); return; }
  body.removeAttribute("aria-busy");
  const canFull = !!(full && full.installed && full.docker && !full.cannot);
  const note = el("span", { class: "saved-note", id: "schedule-saved", hidden: true });
  const cards = el("fieldset", { class: "option-cards" }, el("legend", { class: "visually-hidden", text: "When backups are made" }),
    SCHEDULES.map(([value, title, text]) => el("label", { class: "option-card" },
      el("input", { type: "radio", name: "backup-schedule", value, checked: value === s.mode, onchange: () => chooseSchedule(value) }),
      el("strong", { text: title }), el("small", { text }))));
  body.replaceChildren(cards, note, scheduleState(s, canFull));
  if (focusAfter) $(`input[name=backup-schedule][value=${focusAfter}]`)?.focus();
}

function scheduleState(s, canFull) {
  const scheduled = ["monthly", "weekly", "nightly"].includes(s.mode);
  const parts = [];
  if (scheduled) {
    const makes = [s.key ? "a full backup without media" : null, s.server_job ? "the server's own backup" : null].filter(Boolean);
    const next = s.next ? formatDate(s.next * 1000, true) : "not worked out yet";
    if (makes.length) parts.push(notice("info", `Next backup: ${next}`, `It makes ${makes.join(", then ")}.${s.last_run ? ` Last time, ${formatDate(s.last_run * 1000, true)}: ${s.last_result}` : ""}`));
    else parts.push(notice("warning", "Nothing to back up yet", canFull
      ? "Scheduled full backups need the backup password, kept by Starboard so it can make them with nobody there."
      : "Starboard did not set up your apps, and the server has no backup job. So Starboard has nothing it can make by itself.",
    canFull ? el("button", { type: "button", class: "btn btn--compact", id: "keep-key", onclick: (e) => openKeepKey(e.currentTarget) }, "Keep the backup password") : null));
    // 26 November 2026: with no kept password the schedule only asked the server's job, and nothing said no full backup was made.
    if (!s.key && canFull && makes.length) parts.push(notice("warning", "Full backups are not being made", "A schedule can make a full backup without media only when Starboard keeps the backup password. Until then it asks only the server's own backup job, which is not a full backup of the apps."));
    else if (s.late) parts.push(notice("warning", "The newest full backup is late", "No full backup has finished in the time this schedule allows. Read the last result, or make one now."));
  } else if (s.remind) {
    parts.push(notice("warning", s.newest ? "Your newest backup is more than 30 days old" : "No backup has been made yet",
      s.newest ? `It was made ${formatDate(s.newest * 1000, true)}. Make a backup now.` : "Make a backup now."));
  }
  if (!s.key && canFull && !scheduled) {
    // First run (27 November 2026): a server that never kept the backup password made no full backup by itself for weeks.
    // Say it plainly, in steps, whatever the schedule is.
    parts.push(el("div", { class: "notice", "data-tone": "warning", role: "status" }, icon("key-round"), el("div", { class: "notice__body" },
      el("span", { class: "notice__title", text: "Full backups by themselves are not set up" }),
      el("p", { text: "A full backup without media is made by itself only when Starboard keeps a key made from a backup password. Step 1: choose a backup password (Starboard can suggest one). Step 2: store it where you can find it. Step 3: choose Monthly, Weekly or Nightly under When backups are made." }),
      el("div", { class: "actions" }, el("button", { type: "button", class: "btn btn--compact", id: "keep-key", onclick: (e) => openKeepKey(e.currentTarget) }, "Set up full backups")))));
  }
  if (s.key) {
    const forget = el("button", { type: "button", class: "btn btn--quiet btn--compact", id: "forget-key" }, "Forget it");
    forget.addEventListener("click", () => forgetKey());
    parts.push(el("div", { class: "notice", role: "status" }, icon("key-round"), el("div", { class: "notice__body" },
      el("span", { class: "notice__title", text: "Starboard keeps the key for scheduled full backups" }),
      el("p", { text: `Made from your backup password, never the password itself. Copies go to ${s.key.folder}, ${s.key.pictures ? "with" : "without"} the pictures you added.` })), forget));
  } else if (scheduled && canFull && (s.server_job)) {
    parts.push(el("div", { class: "actions" }, el("button", { type: "button", class: "btn btn--compact", id: "keep-key", onclick: (e) => openKeepKey(e.currentTarget) }, "Also make full backups")));
  }
  return el("div", { class: "stack-2", "aria-live": "polite" }, ...parts);
}

async function chooseSchedule(value) {
  try {
    await api("/api/config/general", { method: "PUT", body: { backup_schedule: value } });
  } catch (e) { problem(e.message); await loadSchedule(); return; }
  await loadSchedule(value);
  const note = $("#schedule-saved");
  if (note) window.SharedComponents.savedHere(note);
  const s = SCHEDULES.find(([v]) => v === value);
  announce(`Saved: ${s ? s[1] : value}`);
}

function openKeepKey(opener) {
  const folder = $("#full-folder")?.value?.trim() || "";
  const pictures = !!$("#full-pictures")?.checked;
  const pw1 = el("input", { class: "input", id: "key-pw-1", type: "password", autocomplete: "new-password", minlength: "10", "aria-describedby": "key-pw-1-hint" });
  const pw2 = el("input", { class: "input", id: "key-pw-2", type: "password", autocomplete: "new-password" });
  const mine = el("input", { class: "input", id: "key-mine", type: "password", autocomplete: "current-password" });
  const field = (label, input, hint) => el("div", { class: "field" }, el("label", { for: input.id, text: label }),
    hint ? el("span", { class: "hint", id: `${input.id}-hint`, text: hint }) : null, input, el("span", { class: "field-error", id: `${input.id}-error`, hidden: true }));
  const go = el("button", { type: "submit", class: "btn btn--primary", form: "key-form", text: "Keep it" });
  const cancel = el("button", { type: "button", class: "btn", text: "Cancel" });
  const form = el("form", { class: "form-stack", id: "key-form", novalidate: true },
    el("p", { text: `Scheduled full backups go into ${folder || "the folder chosen under Full without media"}, ${pictures ? "with" : "without"} the pictures you added. To change either, change it under Full without media first.` }),
    el("p", { class: "small muted", text: "Starboard keeps a key made from the password, never the password itself, in its own folder. Anyone who can read that folder can already read your apps' keys. The backups still open only with the password." }),
    field("A password for the backups", pw1, "At least 10 characters. Write it down: without it, nobody can open the backups, Starboard included."),
    field("The same password again", pw2), field("Your Starboard password", mine));
  // A suggested password is made here, in the browser, and is never sent anywhere but as the backup password itself.
  // Starboard never keeps it: it keeps only a key made from it. It is shown once, with the choice to copy it or save it.
  const sure = el("input", { type: "checkbox", id: "key-sure", disabled: true });
  const shown = el("input", { class: "input", id: "key-shown", type: "text", readonly: true, spellcheck: "false", autocomplete: "off", "aria-label": "The suggested backup password" });
  const suggest = el("button", { type: "button", class: "btn", id: "key-suggest" }, icon("key-round"), "Suggest a password");
  const copyPw = el("button", { type: "button", class: "btn", id: "key-copy-pw" }, icon("copy"), "Copy it");
  const savePw = el("button", { type: "button", class: "btn", id: "key-save-pw" }, icon("download"), "Save it as a file");
  const sureRow = el("label", { class: "check", for: "key-sure" }, sure, el("span", { class: "check__text", text: "I have stored this password where I can find it, such as a password manager" }));
  const box = el("div", { class: "stack-2", id: "key-suggested", hidden: true },
    el("label", { for: "key-shown", text: "Your suggested password. It is shown once." }), shown,
    el("div", { class: "actions" }, copyPw, savePw), sureRow);
  suggest.addEventListener("click", () => {
    const letters = "abcdefghjkmnpqrstuvwxyz23456789"; // no letters that look alike
    const pick = new Uint8Array(24); crypto.getRandomValues(pick);
    const chars = [...pick].map((n) => letters[n % letters.length]);
    const pw = [0, 6, 12, 18].map((i) => chars.slice(i, i + 6).join("")).join("-");
    pw1.value = pw; pw2.value = pw; shown.value = pw; box.hidden = false; sure.checked = false; sure.disabled = false;
    shown.focus(); shown.select();
    announce("A password is suggested and filled in. Store it before you choose Keep it");
  });
  copyPw.addEventListener("click", async () => { const ok = await copyText(shown.value); announce(ok ? "The password is copied" : "Select the password and copy it"); if (!ok) shown.select(); });
  savePw.addEventListener("click", () => {
    const url = URL.createObjectURL(new Blob([`Starboard backup password: ${shown.value}\n`], { type: "text/plain" }));
    const a = el("a", { href: url, download: "starboard-backup-password.txt" });
    document.body.append(a); a.click(); a.remove(); URL.revokeObjectURL(url);
    announce("The password is saved as a file. Move it somewhere private");
  });
  form.insertBefore(el("div", { class: "actions" }, suggest), form.children[2]);
  form.insertBefore(box, form.children[3]);
  const panel = sidePanel({ title: "Keep the backup password", opener, body: [form], foot: [go, cancel] });
  cancel.addEventListener("click", () => panel.close());
  const say = (input, text) => { const e = $(`#${input.id}-error`); e.textContent = text; e.hidden = !text; input.setAttribute("aria-invalid", text ? "true" : "false"); if (text) input.focus(); };
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    [pw1, pw2, mine].forEach((i) => say(i, ""));
    if (pw1.value.length < 10) { say(pw1, "Use at least 10 characters"); return; }
    if (pw1.value !== pw2.value) { say(pw2, "The two passwords are not the same"); return; }
    if (!box.hidden && !sure.checked) { say(pw1, "Store the suggested password first, then tick that you have"); return; }
    go.disabled = true;
    try {
      await api("/api/backup/schedule/key", { method: "POST", body: { password: mine.value, backup_password: pw1.value, folder, pictures } });
      panel.close(false);
      await loadSchedule();
      $("#forget-key")?.focus();
      announce("The backup password is kept for scheduled full backups");
    } catch (err) { say(/not right|attempts/i.test(err.message) ? mine : pw1, err.message); }
    finally { go.disabled = false; }
  });
  pw1.focus();
}

async function forgetKey() {
  const r = await withPassword({
    title: "Forget the key for scheduled full backups?",
    message: "Scheduled backups then make no full backup until you keep the password again. The backups already made still open with the password.",
    confirm: "Forget it", danger: true,
    run: (password) => api("/api/backup/schedule/forget", { method: "POST", body: { password } }),
  });
  if (!r) return;
  await loadSchedule();
  $("input[name=backup-schedule]:checked")?.focus();
  announce("The key is forgotten");
}

// Settings, Updates, Restore: how many versions' copies stay (DASH-109). Settings pattern 2: a select that applies at
// once, with the saved note beside it.
async function showKeepVersions() {
  const row = $("#keep-versions");
  let config;
  try { config = await api("/api/config"); } catch { row.hidden = true; return; }
  const select = el("select", { class: "select", id: "keep-versions-select", "aria-labelledby": "keep-versions-l", "aria-describedby": "keep-versions-h" },
    [5, 10, 20].map((n) => el("option", { value: String(n), text: `${n} versions`, selected: n === config.backup_keep_versions })));
  const note = el("span", { class: "saved-note", hidden: true });
  select.addEventListener("change", async () => {
    try {
      await api("/api/config/general", { method: "PUT", body: { backup_keep_versions: Number(select.value) } });
      window.SharedComponents.savedHere(note);
      if ($("#saved")) await loadSaved();
    } catch (e) { problem(e.message, select); }
  });
  row.replaceChildren(el("li", { class: "setting" },
    el("div", { class: "setting__text" }, el("span", { class: "setting__label", id: "keep-versions-l", text: "Keep the copies of the last" }),
      el("span", { class: "setting__hint", id: "keep-versions-h", text: "Older copies are removed by themselves when a new one is made. Each version can have several copies." })),
    el("div", { class: "setting__control" }, select, note)));
}

// Settings, Updates, Restore: the command to go back names the version before this one.
async function showGoBack() {
  const box = $("#back-command");
  try {
    const r = await api("/api/releases");
    const before = r.all.find((rel) => isNewer(r.current, rel.version));
    // Before 0.40.0 (DASH-596) is safest with the backup the update to 0.40.0 saved: older versions may not understand the
    // settings that 0.40.0 and later write, so the command shown includes --restore.
    if (before) box.querySelector("code").textContent = `./update.sh --to v${before.version}${isNewer("0.40.0", before.version) ? " --restore backups/NAME" : ""}`;
  } catch { /* keeps the example version */ }
  box.append(copyButton(box.querySelector("code").textContent, "the command to go back"));
}

startPage().then((session) => {
  if (!session) return;
  // Restore is on the Backups page since DASH-780: its parts first, then the backups.
  if ($("#back-command")) { showGoBack(); showKeepVersions(); drawRestoreWizard($("#restore-wizard")); }
  if (!$("#download")) return;
  $("#download").addEventListener("click", download);
  // Each tab asks for its own figures when it is first opened, not before (a hidden tab makes no request).
  whenOpen($("#full-body"), () => { loadFull(); loadServer(); });
  whenOpen($("#schedule-body"), () => loadSchedule());
  whenOpen($("#copies-body"), loadCopies);
  whenOpen($("#saved"), loadSaved);
});
