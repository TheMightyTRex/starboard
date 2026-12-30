// Check for updates now, for plug-ins (owner, 26 November 2026): Starboard reads each plug-in catalogue again, however
// recently it read them, and says when it last did, which ones did not answer and why. Used by the Catalogue, a plug-in's
// Versions tab and Settings, Plug-ins, Manage. Loaded only by those pages: nothing here runs until the button is pressed.

let catalogueSaid = null;  // what the last check said, kept across the page being drawn again: { text, failed: [{name, error}] }

// When the catalogues were last read, in words. read: { read_at (seconds, 0 for never), errors }.
function catalogueReadWords(read) {
  if (!read || !read.read_at) return "The catalogues have not been read since Starboard started.";
  return `The catalogues were last checked ${checkedWhen(read.read_at)}.${read.errors ? ` ${read.errors === 1 ? "One" : read.errors} did not answer.` : ""}`;
}

// The words after a check: what was read, how many plug-ins have a newer version, and what did not answer.
function catalogueCheckWords(got) {
  if (got.too_soon) return got.said;
  const n = got.catalogues.length, u = got.updates || 0;
  const read = `Read ${n} ${n === 1 ? "catalogue" : "catalogues"}.`;
  const found = u ? `${u} ${u === 1 ? "plug-in has" : "plug-ins have"} a newer version.` : "No plug-in has a newer version.";
  const failed = got.catalogues.filter((c) => !c.ok);
  return `${read} ${found}${failed.length ? ` ${failed.length === 1 ? "One catalogue" : `${failed.length} catalogues`} did not answer.` : ""}`;
}

// The button, when the catalogues were last read, and (after a check) what it found. onDone(got) draws the page again;
// the button is drawn again with it, so focus is put back on it, and the words are announced politely.
function catalogueCheck({ read, onDone, id = "pl-check-now", whenId = "" }) {
  // whenId: the page already says when they were read, in the line with that id, so this adds no second one.
  const when = whenId ? null : el("p", { class: "small muted", id: `${id}-when`, text: catalogueReadWords(read) });
  const button = SharedComponents.checkNow({ id });
  button.setAttribute("aria-describedby", whenId || `${id}-when`);
  const said = catalogueSaid;
  catalogueSaid = null;
  const out = el("div", { class: "stack-2", id: `${id}-result` });
  if (said) {
    out.append(...[el("p", { class: "small", text: said.text }),
      said.failed.length ? el("ul", { class: "settings-rows", "aria-label": "Catalogues that did not answer" },
        said.failed.map((c) => el("li", { class: "setting" }, el("div", { class: "setting__text" },
          el("span", { class: "setting__label" }, c.name, " ", chip(...STATUS.notResponding)),
          el("span", { class: "setting__hint", text: c.error ? `${c.error.replace(/^That address did not answer: /, "The catalogue did not answer: ")}.`.replace(/\.\.$/, ".") : "" }))))) : null].filter(Boolean));
  }
  button.addEventListener("click", async () => {
    if (button.getAttribute("aria-disabled")) return;
    button.setAttribute("aria-disabled", "true");
    button.lastChild.textContent = "Checking…";
    announce("Reading the plug-in catalogues…");
    let text, failed = [];
    try {
      const got = await api("/api/plugins/catalogue/check", { method: "POST" });
      text = catalogueCheckWords(got);
      failed = got.too_soon ? [] : got.catalogues.filter((c) => !c.ok).map((c) => ({ name: c.name, error: c.error }));
    } catch (e) { text = `Starboard could not check: ${e.message}`; }
    catalogueSaid = { text, failed };
    announce(text);
    if (onDone) await onDone();
    // The page is drawn again with the button: focus stays on it, so it is not lost to the page.
    document.getElementById(id)?.focus();
  });
  return el("div", { class: "stack-2", "data-catalogue-check": "" }, el("div", { class: "actions" }, button), when, out);
}

// The plug-in update list (owner, 26 November 2026), the same on Settings, Plug-ins, Manage and Settings, Updates,
// Plug-ins, and laid out as System, Apps, Updates is: a summary with when it was last checked, Check for updates now and
// Update all, a table with the version you have beside the new one, ticks and Update chosen, What is new, and the result
// said in a live region. The rows come from /api/plugins/updates; the update is the batch Install all updates runs
// (a copy first, a check afterwards, the way back by itself), with the Starboard password asked once.

// What is new in one plug-in's waiting update (a slide-out, read from its new manifest only when pressed).
async function pluginWhatsNew(t, opener) {
  const pid = t.id.split(":")[1];
  const panel = sidePanel({ title: `What is new in ${t.name} ${t.latest}`, opener, wide: true, body: [el("p", { class: "muted", role: "status", text: "Reading the notes…" })] });
  let s;
  try { s = await api(`/api/plugins/${encodeURIComponent(pid)}/update`, { method: "POST", body: { preview: true } }); }
  catch (e) { panel.setBody([notice("danger", "Starboard could not read the notes", e.message)]); return; }
  const notes = s.whats_new?.length
    ? s.whats_new.map((v) => el("section", { class: "release-notes" }, el("h3", { text: `Version ${v.version}${v.date ? `, ${v.date}` : ""}` }),
      ...v.sections.flatMap((sec) => [el("h4", { text: sec.type }), el("ul", {}, sec.items.map((x) => el("li", {}, ...changeParts(x))))])))
    : [el("p", { text: s.changelog || "Its maker did not list what changed in this version." })];
  const perms = s.new_permissions?.length
    ? [notice("warning", "New permissions", `Version ${s.version} asks for more than ${s.from}: ${s.new_permissions.join(", ")}. Update it on its own page, where each one is explained.`),
      el("p", {}, el("a", { class: "btn", href: `/settings-plugin.html?id=${encodeURIComponent(pid)}` }, "Open its page"))] : [];
  panel.setBody([...perms, ...notes]);
}

const PLUGIN_UPDATE_WAIT = "Waits for you";

// A plug-in's status cell, the same on every page: Update available, New permissions (words and a shape) and Waits for you,
// then what the new permissions are and what is new.
function pluginStatus(t, { extraChips = [] } = {}) {
  if (!t.update_available) return t.can_roll_back ? [chip(...STATUS.upToDate), el("div", { class: "small muted", text: `Version ${t.roll_back_to} is kept for Roll back` })] : chip(...STATUS.upToDate);
  const perms = t.new_permissions?.length ? t.new_permissions.map((p) => `${p.words} (${p.risk} risk)`).join("; ") : "";
  const parts = [chip(...STATUS.updateAvailable), perms ? chip("New permissions", "warning", "triangle-alert") : null,
    t.held ? chip(PLUGIN_UPDATE_WAIT, "muted", "pause") : null, ...extraChips].filter(Boolean);
  const words = [perms ? `New permissions: ${perms}.` : "", t.held ? `${t.held}.` : "", t.note].filter(Boolean).join(" ");
  return [el("div", { class: "chips" }, parts), words ? el("div", { class: "small muted", text: words }) : null];
}

function pluginUpdatesArea({ mount, full = false, manage = false }) {
  // manage: Settings, Plug-ins, Manage (owner, 28 November 2026: "Plugin updates and your plugins don't need to be in 2 groups"):
  // one list with a row for each plug-in you added, its update in the same row, and Needs an update as a filter.
  let data = null, batch = null, plugins = null, filter = "all";
  const chosen = new Set();
  const summaryId = "plu-summary", live = el("div", { class: "visually-hidden", role: "status", "aria-live": "polite", id: "plu-live" });
  const result = el("div", { class: "stack-2", id: "plu-result" });
  const batchBox = el("div", { id: "plu-batch" });
  const ready = () => data.items.filter((t) => t.update_available);
  const goes = (t) => t.update_available && !t.held;  // what Update all takes: not a plug-in that waits for you

  const entries = () => {
    if (!manage) return data.items.map((t) => ({ t }));
    const byId = new Map(data.items.map((t) => [t.id, t]));
    return plugins.plugins.map((p) => ({ p, t: byId.get(`plugin:${p.id}`) || null }))
      .sort((x, y) => Number(!!y.t?.update_available) - Number(!!x.t?.update_available) || x.p.name.localeCompare(y.p.name));
  };
  const rowOf = ({ p, t }, anyTick) => {
    const id = p?.id || t.id.split(":")[1], name = p?.name || t.name;
    const page = `/settings-plugin.html?id=${encodeURIComponent(id)}`;
    const acts = [];
    if (t?.update_available) {
      const b = el("button", { type: "button", class: "btn btn--compact" }, "What is new", el("span", { class: "visually-hidden", text: ` in ${name}` }));
      b.addEventListener("click", () => pluginWhatsNew(t, b));
      acts.push(b);
      if (t.held) acts.push(el("a", { class: "btn btn--compact btn--primary", href: page }, "Update on its page", el("span", { class: "visually-hidden", text: `: ${name}` })));
    }
    if (full && t?.can_roll_back) {
      const r = el("button", { type: "button", class: "btn btn--compact" }, icon("undo-2"), `Roll back to ${t.roll_back_to}`, el("span", { class: "visually-hidden", text: `: ${name}` }));
      r.addEventListener("click", () => rollBack(t, r));
      acts.push(r);
    }
    const sys = p?.system || t?.system;
    let status;
    if (manage) {  // the state first, then the update: Active, Update available, New permissions, Waits for you
      const note = t?.update_available ? pluginStatus(t) : [el("div", { class: "list-status__note", text: t?.can_roll_back ? `Up to date. Version ${t.roll_back_to} is kept for Roll back` : "Up to date" })];
      status = [el("div", { class: "chips" }, chip(...chipOf(p)), slotChip(p, plugins.media_server)), ...[].concat(note)];
      for (const w of webLinks(p, true) || []) acts.push(w);
      acts.push(el("a", { class: "btn btn--compact", href: page }, "Settings", el("span", { class: "visually-hidden", text: ` for ${name}` })));
      acts.push(stateButton(p, reload, false, plugins.media_server));
    } else status = t ? pluginStatus(t) : "";
    const by = manage ? (p.builtin ? "Built into Starboard" : p.author ? `By ${p.author}` : "") : "";
    const more = manage ? [p.note ? el("div", {}, el("strong", { text: p.note })) : null, p.store ? el("div", {}, storeLink(p)) : null, systemChip(sys) ? el("div", {}, systemChip(sys)) : null, systemLine(sys, true)].filter(Boolean)
      : systemChip(sys) ? [el("div", {}, systemChip(sys))] : [];
    const ticked = t && goes(t);
    return { id: t?.id || `plugin:${id}`, selected: ticked && chosen.has(t.id), name: updateName({ tick: ticked ? updateTick(t.id, name, chosen, bar, !!batch?.running()) : null, spacer: anyTick,
      picture: pluginLogo({ name, logo: p?.logo || t?.logo }, { compact: true }), name, href: page, sub: by || null, more: more.length ? more : null }),
      installed: t?.current || p?.version || "Not known", latest: t?.update_available ? t.latest : "", status, actions: acts };
  };
  const table = () => {
    const all = entries();
    if (!all.length && manage) return emptyState("No plug-ins yet", "Add one from the catalogue.", el("a", { class: "btn btn--primary", href: "/settings-plugins-catalogue.html" }, icon("layout-grid"), "Open the catalogue"));
    if (!all.length) return emptyState("No plug-ins to update", "Plug-ins you add from the catalogue are listed here.", el("a", { class: "btn", href: "/settings-plugins-catalogue.html" }, "Open the catalogue"));
    const shown = filter === "update" ? all.filter((e) => e.t?.update_available) : all;
    if (!shown.length) return emptyState("No plug-in needs an update", "Every plug-in is up to date.");
    const anyTick = shown.some((e) => e.t && goes(e.t));
    return updateTable({ caption: manage ? "Your plug-ins, with their updates" : "Updates for your plug-ins", nameLabel: "Plug-in", wide: manage, rows: shown.map((e) => rowOf(e, anyTick)) });
  };

  // Show: All plug-ins or Needs an update, on the one list. The count is in each name; the new count is said politely.
  const filters = () => {
    const n = ready().length, all = entries().length;
    const mk = (key, words) => {
      const b = el("button", { type: "button", class: "filter-chip", id: `plu-show-${key}`, "aria-pressed": String(filter === key), text: words });
      b.addEventListener("click", () => { filter = key; draw(); announce(`${key === "update" ? "Needs an update" : "All plug-ins"}: showing ${key === "update" ? n : all}`); document.getElementById(`plu-show-${key}`)?.focus(); });
      return b;
    };
    return el("div", { class: "filter-chips", role: "group", "aria-label": "Show" }, mk("all", `All plug-ins (${all})`), mk("update", `Needs an update (${n})`));
  };

  const rollBack = async (t, opener) => {
    const pid = t.id.split(":")[1];
    try {
      const r = await updateWithPassword({ title: `Roll back ${t.name} to ${t.roll_back_to}?`, confirm: "Roll back",
        steps: [`${t.name} goes back to the version you had before, with no download.`, `Version ${t.current} is kept, in case you want it again.`],
        send: (password) => api(`/api/plugins/${encodeURIComponent(pid)}/rollback`, { method: "POST", body: { password } }) });
      if (!r) { opener?.focus(); return; }
      const job = taskJob({ title: `Rolling ${t.name} back to ${t.roll_back_to}`, url: r.job, failedWord: "Stopped here", returnTo: "plu-h" });
      job.open();
      const j = await job.follow((x) => ({ title: x.title, text: x.text }));
      await load();
      draw();
      announce(`${j.title || "Roll back finished"}. ${j.text || ""}`);
    } catch (e) { problem(e.message, opener); }
  };

  const chosenBar = updateSelectionBar({ id: "plu-chosen", onUpdate: (b) => batch.install(b, [...chosen]), onClear: () => { chosen.clear(); draw(); announce("None chosen"); } });
  const bar = () => chosenBar.set(chosen.size, !!batch?.running());

  const summaryText = () => updateSummary({ checkedAt: data.read.read_at, count: ready().length,
    extra: ready().some((t) => t.held) ? [`${ready().filter((t) => t.held).length} waiting for you`] : [] });

  const head = () => {
    const n = ready().filter(goes).length;
    const all = el("button", { type: "button", class: "btn btn--primary", id: "plu-update-all", "aria-haspopup": "dialog", disabled: !n || !!batch?.running() },
      icon("circle-arrow-up"), n ? `Update all (${n})` : "Update all");
    all.addEventListener("click", () => batch.install(all));
    // Check now and Update all sit side by side in one row, whatever the check said: what it said goes under them.
    const check = catalogueCheck({ read: data.read, onDone: reload, id: "plu-check", whenId: summaryId });
    const button = check.querySelector("#plu-check");
    const said = [...check.children].filter((n) => !n.contains(button));
    return [el("div", { class: "actions" }, button, all), ...said,
      el("p", { class: "small muted", id: summaryId, text: summaryText() }), manage ? filters() : null].filter(Boolean);
  };

  const autoSection = () => {
    const a = data.auto;
    const input = el("input", { type: "checkbox", id: "plu-auto", checked: a.active });
    input.addEventListener("change", async () => {
      try { await saveGeneral({ [a.key]: input.checked }, true); a.active = input.checked; announce(`Plug-ins ${input.checked ? "update by themselves" : "wait for you"}.`); }
      catch (e) { input.checked = !input.checked; problem(e.message, input); }
    });
    const last = a.last ? ` Last checked ${timeAgo(a.last.at * 1000)}: ${a.last.runs.length ? a.last.runs.map((r) => `${r.name} ${(RUN_WORDS[r.state] || RUN_WORDS.failed)[0].toLowerCase()}`).join(", ") : "nothing to update"}.` : "";
    return el("section", { class: "settings-section", "aria-labelledby": "plu-auto-h" },
      el("div", { class: "settings-section__head" }, el("h2", { id: "plu-auto-h", text: "Update by themselves" }),
        el("p", { class: "small muted", text: `Plug-ins that ask for new permissions never update by themselves. They update in ${data.hours_words}, set in Settings, Updates.` })),
      el("ul", { class: "settings-rows" }, el("li", { class: "setting" },
        switchRow("Plug-ins: update by themselves", `Inactive: they wait for you, and you are told when an update is ready.${last}`, input),
        el("dl", { class: "facts small" }, el("dt", { text: "Copy first" }), el("dd", { text: a.safety.copy }),
          el("dt", { text: "Checked by" }), el("dd", { text: a.safety.check }), el("dt", { text: "Way back" }), el("dd", { text: a.safety.back })))));
  };

  // DASH-939: a plug-in added from a zip finds its updates in the GitHub repository its manifest names.
  const repoSection = () => {
    const r = data.repo;
    const input = el("input", { type: "checkbox", id: "plu-repo", checked: r.active });
    input.addEventListener("change", async () => {
      try { await saveGeneral({ plugin_repo_updates: input.checked }, true); r.active = input.checked; announce(`GitHub ${input.checked ? "is checked" : "is not checked"} for plug-in updates.`); }
      catch (e) { input.checked = !input.checked; problem(e.message, input); }
    });
    const words = (w) => `${w.name}: ${w.repository}${w.error ? `. Not read: ${w.error}` : w.checked ? `. Checked ${timeAgo(w.checked * 1000)}` : ""}`;
    return el("section", { class: "settings-section", "aria-labelledby": "plu-repo-h" },
      el("div", { class: "settings-section__head" }, el("h2", { id: "plu-repo-h", text: "Updates from GitHub" }),
        el("p", { class: "small muted", text: "A plug-in added from a zip file is in no catalogue. If its manifest names a public GitHub repository as its homepage, Starboard checks that repository's latest release every 6 hours at most. It sends nothing but the repository's name, and a private repository is not checked. Such an update never installs by itself." })),
      el("ul", { class: "settings-rows" }, el("li", { class: "setting" },
        switchRow("Plug-ins: check their GitHub repositories", r.active ? "Active: the plug-ins listed here are checked." : "Inactive: only catalogues are checked.", input),
        r.watching.length ? el("ul", { class: "small" }, r.watching.map((w) => el("li", { text: words(w) }))) : el("p", { class: "small muted", text: "No plug-in names a GitHub repository." }))));
  };

  const historySection = () => el("section", { class: "settings-section", "aria-labelledby": "plu-history-h" },
    el("div", { class: "settings-section__head" }, el("h2", { id: "plu-history-h", text: "History" }),
      el("p", { class: "small muted", text: "The last plug-in updates and roll backs, by you or by themselves, with what each said." })),
    el("ul", { class: "settings-rows", "aria-labelledby": "plu-history-h" }, (data.recent.length ? data.recent : [null]).map((r) => {
      if (!r) return el("li", { class: "setting" }, el("div", { class: "setting__text" }, el("span", { class: "setting__hint", text: "No plug-in has been updated yet." })));
      const [word, tone] = RUN_WORDS[r.state] || RUN_WORDS.failed;
      const change = r.action === "rollback" ? `Back to ${r.to}` : r.from && r.to ? `${r.from} to ${r.to}` : r.to || "";
      return el("li", { class: "setting" }, el("div", { class: "setting__text" },
        el("span", { class: "setting__label" }, r.name, " ", chip(word, tone)),
        el("span", { class: "setting__hint", text: [change, `${r.action === "rollback" ? "rolled back" : "updated"} ${byWords(r.by)}`, r.started_at ? timeAgo(Date.parse(r.started_at)) : ""].filter(Boolean).join(" · ") }),
        r.said ? el("span", { class: "setting__hint", text: r.said }) : null));
    })));

  const load = async () => {
    [data, plugins] = await Promise.all([api("/api/plugins/updates"), manage ? api("/api/plugins") : null]);
  };
  const draw = () => {
    const had = document.activeElement?.id;
    const act = document.activeElement, inRow = act?.closest?.("tr[data-key]");  // a button in a row: focus goes to the same place after a redraw
    const mark = inRow && !act.id ? { key: inRow.dataset.key, i: [...inRow.querySelectorAll("button, a[href], input")].indexOf(act) } : null;
    const heading = manage ? "pl-yours-h" : "plu-h";
    const active = manage ? plugins.plugins.filter((p) => p.state === "enabled").length : 0;
    const sections = [el("section", { class: "settings-section", id: manage ? "pl-yours" : "plu", "aria-labelledby": heading },
      el("div", { class: "settings-section__head" }, el("h2", { id: heading, tabindex: "-1", text: manage ? "Your plug-ins" : full ? "Ready to update" : "Plug-in updates" }),
        el("p", { class: "small muted", text: manage ? `${plugins.plugins.length} added, ${active} active. Turn each on or off, open its settings or update it. Each update keeps a copy of the plug-in first, checks the new version afterwards and goes back by itself if it does not answer. Nothing changes without your Starboard password.`
          : "Each update keeps a copy of the plug-in first, checks the new version afterwards and goes back by itself if it does not answer. Nothing changes without your Starboard password." })),
      ...head(), result, batchBox, table(),
      chosenBar.node,
      manage ? el("div", { class: "actions" }, el("a", { class: "btn", href: "/settings-plugins-catalogue.html" }, icon("plus"), "Add a plug-in")) : null,
      live)];
    if (full) sections.push(autoSection(), repoSection(), historySection());
    else sections.push(el("p", { class: "small muted" }, "The setting for updating by themselves, and the history of updates, are in ", el("a", { href: "/settings-updates.html#up-plugins", text: "Updates, Plug-ins" }), "."));
    mount.replaceChildren(...sections);
    const b = batch.node();
    if (b) batchBox.replaceChildren(b);
    bar();
    if (had && document.getElementById(had)) document.getElementById(had).focus();
    else if (mark) {
      const row = [...mount.querySelectorAll("tr[data-key]")].find((r) => r.dataset.key === mark.key);
      const spots = row ? [...row.querySelectorAll("button, a[href], input")] : [];
      (spots[mark.i] || spots[spots.length - 1])?.focus();
    }
  };
  const reload = async () => { try { await load(); } catch { return; } draw(); };
  batch = updateBatchPanel({ mount: batchBox, result, kinds: ["plugin"], ready: () => ready().filter(goes).length,
    onSettled: async () => { chosen.clear(); await reload(); },
    onClosed: () => { batchBox.replaceChildren(); draw(); const h = document.getElementById("plu-h"); h?.focus(); announce("Install all updates closed."); } });
  const started = load().then(async () => {
    if (!full && !manage && !data.items.length) { mount.replaceChildren(); return; }  // Manage with no plug-ins says so itself
    draw();
    const latest = (await api("/api/updates").catch(() => null))?.batch;  // a batch that began earlier is shown again
    if (latest) batch.show(latest);
  }).catch((e) => { mount.replaceChildren(notice("danger", "Could not list the plug-in updates", e.message)); });
  started.reload = reload;
  return started;
}

document.addEventListener("DOMContentLoaded", () => {
  if ($("#plugin-updates[data-full]")) {  // Settings, Updates, the Plug-ins tab (DASH-780)
    pluginUpdatesArea({ mount: $("#plugin-updates"), full: true }).then(() => $("#plugin-updates").removeAttribute("aria-busy"));
  }
});
