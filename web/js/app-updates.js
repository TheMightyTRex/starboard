// Settings, Updates, the Apps tab (DASH-780; it was System, Apps, Updates): every app on the Apps page, in the same categories and order, with the container it runs in, the
// version installed and the newest one. Update all is the page's one action; to update some, tick them and use
// Update chosen in the selection bar (DESIGN-SYSTEM.md section 10: no Update on every row). Checking asks each image's registry; updating downloads
// the new image and restarts the app with Docker Compose. Needs Docker access (see About and updates).

let data = null;  // config is settings-core.js's
let poll = null;
let busyBefore = false;
const chosen = new Set(); // ids ticked for Update chosen

const PHASE = {
  queued: "Waiting to start", downloading: "Downloading", downloaded: "Downloaded, waiting to install",
  installing: "Installing", done: "Updated", failed: "Update failed",
};

function jobItem(row) {
  return row.container && data.job && !data.job.finished ? data.job.items[row.container.name] : null;
}

function lastResult(row) {
  return row.container && data.job?.finished ? data.job.items[row.container.name] : null;
}

const busy = () => !!(data?.job && !data.job.finished);
const safe = (r) => r.update && !r.big_change;

function statusCell(row) {
  const item = jobItem(row);
  if (item) {
    const words = item.phase === "downloading" ? `${PHASE.downloading}, ${Math.round(item.pct)}%` : PHASE[item.phase] || item.phase;
    return chip(words, "info");
  }
  const done = lastResult(row);
  // The chip holds no version (DASH-309, R3): the version is in the small line beside it.
  if (done?.phase === "done") return [chip("Updated", "success"), done.version ? el("div", { class: "small muted", text: `Now ${done.version}` }) : null];
  if (done?.phase === "failed") return [chip(...STATUS.failed), el("div", { class: "small", text: done.error || "" })];
  if (!row.container) return chip("No container found", "muted");
  if (row.update) return chip(...(row.big_change ? STATUS.checkFirst : STATUS.updateAvailable));
  if (row.error) return [chip("Cannot check", "muted"), el("div", { class: "small muted", text: row.error })];
  if (data.checked_at && !row.unknown) return chip(...STATUS.upToDate);
  if (data.checked_at) return chip("Cannot check", "muted");
  return chip(...STATUS.notChecked);
}

// The Progress column: the shared bar for a download in progress (DASH-803). The chip keeps the words and the percent.
function progressCell(row) {
  const item = jobItem(row);
  if (!item || item.phase !== "downloading") return null;
  const bar = SharedComponents.progress({ label: `Downloading ${row.name}`, value: item.pct, max: 100 });
  SharedComponents.setProgress(bar, item.pct, `${Math.round(item.pct)}%`);
  return bar;
}

function actionCell(row) {
  if (!row.update || jobItem(row)) return null;
  // What is new: the changes in the waiting update, from the app's own changelog (Reelix).
  return row.changelog ? el("button", { type: "button", class: "btn btn--compact",
    onclick: (e) => openAppChanges({ app: row.id, name: row.name, from: row.container?.version || "", to: row.latest || "", opener: e.currentTarget }) },
    "What is new", el("span", { class: "visually-hidden", text: ` in ${row.name}` })) : null;
}

// A tick for each app with an update; the selection bar updates the ticked ones.
function chooseBox(row) {
  if (!row.update || jobItem(row)) { chosen.delete(row.id); return null; }
  const box = el("input", { type: "checkbox", id: `choose-${row.id}`, class: "updates-choose", "aria-label": `Choose ${row.name}`,
    checked: chosen.has(row.id), disabled: busy() });
  box.addEventListener("change", () => {
    if (box.checked) chosen.add(row.id); else chosen.delete(row.id);
    const tr = box.closest("tr");
    if (tr) { if (box.checked) tr.setAttribute("aria-selected", "true"); else tr.removeAttribute("aria-selected"); }
    selectionBar();
  });
  return box;
}

function selectionBar() {
  const n = chosen.size;
  $("#updates-chosen").hidden = !n;
  $("#updates-chosen-text").textContent = `${n} chosen`;
  $("#update-chosen").disabled = busy() || !n;
}

function tableFor(rows, caption) {
  // The same table every list of updates uses (update-table.js); Apps has an Image column as well.
  // The Progress column is there while an update runs (DASH-803).
  const extra = [{ key: "image", label: "Image" }, ...(busy() ? [{ key: "progress", label: "Progress" }] : [])];
  return updateTable({ caption, nameLabel: "App", extra, rows: rows.map((r) => {
    const c = r.container;
    return { id: r.id, thId: `update-${r.id}`,
      name: updateName({ tick: chooseBox(r), spacer: rows.some((x) => x.update && !jobItem(x)), picture: appIcon(r, "app-icon app-icon--compact"), name: r.name,
        sub: c ? `${c.name} · ${c.status || c.state}` : "Choose its container in Manage apps" }),
      extra: { image: c ? el("code", { text: c.image }) : "None", progress: progressCell(r) },
      installed: c ? (c.version || (c.created ? `Built ${formatDate(c.created)}` : "Not known")) : "",
      latest: r.latest || "", latestWords: !r.latest && r.update ? "A newer build is waiting" : "", status: statusCell(r), actions: actionCell(r) };
  }) });
}

function render() {
  const rows = data.items;
  const groups = [...(config.groups || [])];
  const sections = [];
  for (const g of groups) {
    const inGroup = rows.filter((r) => !r.background && r.group === g);
    if (inGroup.length) sections.push([g, inGroup]);
  }
  const loose = rows.filter((r) => !r.background && !groups.includes(r.group));
  if (loose.length) sections.push(["Other apps", loose]);
  const background = rows.filter((r) => r.background);
  if (background.length) sections.push(["Other services", background]);
  // Keep focus on the same button or tick across the redraw.
  const active = document.activeElement?.closest?.("#updates") ? document.activeElement : null;
  const focused = active && !active.id ? active.textContent : null;
  const focusedId = active?.id || null;
  $("#updates").replaceChildren(...sections.map(([name, list], i) => el("section", { class: "media-section", "aria-labelledby": `ug-${i}` },
    el("h2", { class: "group-heading", id: `ug-${i}`, text: name }), tableFor(list, `Updates for ${name}`))));
  if (focusedId) document.getElementById(focusedId)?.focus();
  else if (focused) [...$$("#updates button")].find((b) => b.textContent === focused)?.focus();
  selectionBar();

  const available = rows.filter((r) => r.update);
  const all = rows.filter(safe);
  const updateAll = $("#update-all");
  updateAll.disabled = busy() || !all.length;
  $("span", updateAll).textContent = busy() ? "Updating…" : all.length ? `Update all (${all.length})` : "Update all";
  $("#check-updates").disabled = busy();
  $("span", $("#check-updates")).textContent = "Check now"; // the same label before and after a first check (owner, 26 November 2026)
  const missing = rows.filter((r) => !r.container).length;
  $("#updates-summary").textContent = busy() ? "Updating. Apps restart for a moment as they update."
    : updateSummary({ checkedAt: data.checked_at || 0, restored: !!data.restored, count: available.length,
      extra: missing ? [`${missing} ${missing === 1 ? "app has" : "apps have"} no container found`] : [] });
  $("#updates-log").hidden = !data.job?.finished || !data.job.log;
  $("#updates-log-text").textContent = data.job?.log || "";

  if (busy() && !poll) poll = setInterval(() => { if (!document.hidden) refresh(); }, 1500); // a hidden tab waits
  if (!busy() && poll) { clearInterval(poll); poll = null; }
  if (busyBefore && !busy()) announce("The update has finished");
  busyBefore = busy();
}

function showUnavailable() {
  $("#updates-summary").textContent = "Updates need Docker access, which is inactive.";
  $("#check-updates").disabled = true;
  $("#updates-notice").replaceChildren(el("div", { class: "notice", role: "status" }, icon("info"),
    el("div", { class: "notice__body" },
      el("span", { class: "notice__title", text: "Starboard cannot reach your apps' containers" }),
      el("p", {}, "To check and install updates, Starboard needs access to Docker on the server. That access is full control of Docker, so it is inactive unless you choose it. ",
        el("a", { href: "/settings-about.html#access", text: "What Starboard can access, and how to change it" }), "."))));
}

async function refresh() {
  try {
    data = await api("/api/containers");
    if (!data.available) return showUnavailable();
    render();
    if (!busy()) appChangeNotices(); // the versions were just compared, so a finished update shows its notice
  } catch (e) {
    $("#updates-summary").textContent = e.message;
  }
}

async function check() {
  const button = $("#check-updates");
  button.disabled = true;
  $("#updates-summary").textContent = "Checking for updates. This asks each image's registry and can take a minute.";
  try {
    data = await api("/api/containers/check", { method: "POST" });
    render();
    announce($("#updates-summary").textContent);
  } catch (e) {
    $("#updates-summary").textContent = `Could not check: ${e.message}`;
  } finally {
    button.disabled = busy();
  }
}

async function runUpdate(rows) {
  const names = rows.map((r) => r.name);
  const list = names.length > 2 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)}` : names.join(" and ");
  const ok = await confirmDialog({
    title: rows.length === 1 ? `Update ${names[0]}?` : `Update ${rows.length} apps?`,
    message: `${list} ${rows.length === 1 ? "restarts" : "restart"} for a moment. Anything that depends on ${rows.length === 1 ? "it" : "them"} restarts too.`,
    confirm: rows.length === 1 ? `Update ${names[0]}` : `Update ${rows.length} apps`,
  });
  if (!ok) return;
  try {
    data = await api("/api/containers/update", { method: "POST", body: { ids: rows.map((r) => r.id) } });
    chosen.clear();
    render();
    announce(`Updating ${list}`);
  } catch (e) {
    problem(`Not started: ${e.message}`);
  }
}

// ?app=storyarr (Storyarr's Upgrade now, through BOOK_UPGRADE_URL): check straight away and go to that app.
async function openFor(wanted) {
  await check();
  const key = wanted.toLowerCase();
  const row = (data.items || []).find((r) => r.id.toLowerCase() === key || r.name.toLowerCase() === key);
  const cell = row && document.getElementById(`update-${row.id}`);
  if (!cell) return;
  cell.scrollIntoView({ block: "center" });
  cell.focus({ preventScroll: true });
  announce(row.update ? `${row.name} can be updated to ${row.latest || "a newer build"}` : `${row.name} is up to date`);
}

// Jellystat version 1 is archived: an install that has it is offered the move to the maintained version 2, in words
// (DASH-870). Nothing changes until the person accepts, and the old one stops only when they say the new one works.
async function showJellystatMove() {
  const slot = $("#jellystat-move");
  let st;
  try { st = await api("/api/jellystat/move"); } catch { return; }
  if (!st || st.state === "none") { slot.replaceChildren(); return; }
  const list = (items) => el("ul", {}, ...items.map((t) => el("li", { text: t })));
  const act = async (url, title, message, confirm) => {
    const pw = passwordInput("jellystat-move-password");
    if (!(await confirmDialog({ title, message, confirm, fields: [passwordField(pw)] }))) return;
    try {
      await api(url, { method: "POST", body: { password: pw.value } });
      announce("Started. This takes a few minutes");
      slot.prepend(el("p", { class: "small", role: "status", text: "Started. This takes a few minutes. Open this page again then." }));
    } catch (e) { slot.prepend(el("p", { class: "small", role: "alert", text: e.message })); }
  };
  const body = [el("span", { class: "notice__title", text: st.title || "Jellystat" }), el("p", { text: st.words || "" })];
  if (st.state === "offer") {
    body.push(el("p", { class: "small" }, el("strong", { text: "What is kept" })), list(st.kept || []),
      el("p", { class: "small" }, el("strong", { text: "What is lost" })), list(st.lost || []));
    const go = el("button", { type: "button", class: "btn btn--primary", text: "Move to the new Jellystat" });
    go.addEventListener("click", () => act("/api/jellystat/move/start", "Move to the new Jellystat?",
      "Starboard first asks the old Jellystat for a backup, then starts the new one beside it. The old one keeps running.", "Start the move"));
    body.push(el("div", { class: "actions" }, go));
  } else if (st.state === "started") {
    if (st.v2_url) body.push(el("p", { class: "small" }, "The new Jellystat is at ", el("a", { href: st.v2_url.replace("127.0.0.1", location.hostname), text: st.v2_url.replace("127.0.0.1", location.hostname) }), "."));
    if (st.note) body.push(el("p", { class: "small", text: st.note }));
    const done = el("button", { type: "button", class: "btn btn--primary", text: "Finish the move" });
    done.addEventListener("click", () => act("/api/jellystat/move/finish", "The new Jellystat works?",
      "The old Jellystat stops. Its folders and your backup are kept, nothing is deleted.", "Stop the old one"));
    body.push(el("div", { class: "actions" }, done));
  }
  slot.replaceChildren(el("div", { class: "notice", role: "status" }, icon("info"), el("div", { class: "notice__body" }, ...body)));
}

// settings-core.js starts it with the page's other parts, once config is read (SETTINGS_STARTS).
async function startAppUpdates() {
  $("#check-updates").addEventListener("click", check);
  $("#update-all").addEventListener("click", () => runUpdate(data.items.filter(safe)));
  $("#update-chosen").addEventListener("click", () => runUpdate(data.items.filter((r) => chosen.has(r.id) && r.update)));
  $("#clear-chosen").addEventListener("click", () => {
    chosen.clear();
    render();
    announce("None chosen");
    $("#updates input.updates-choose")?.focus();
  });
  await refresh();
  showJellystatMove();
  document.addEventListener("visibilitychange", () => { if (!document.hidden && poll) refresh(); }); // catch up at once
  const wanted = new URLSearchParams(location.search).get("app");
  if (wanted && data.available) openFor(wanted);
}
SETTINGS_STARTS.push(["#up-apps", "startAppUpdates"]);
