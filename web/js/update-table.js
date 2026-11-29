// The one layout for every list of updates (owner, 26 November 2026: System, Apps, Updates is the standard): a table with
// the item, the version you have beside the new one, its status and what you can do, ticks with Update chosen in a
// selection bar, and one line that says when it was last checked and how many updates wait. Used by Apps, Updates,
// Settings, Updates and Settings, Updates, Plug-ins (and Manage). Loaded only by those pages.

// "Last checked at 14:02 · 3 updates available". checkedAt: seconds, or 0 for never; names: what is waiting (optional);
// missed: what could not be checked, in words (optional); extra: more facts to add after a dot.
function updateSummary({ checkedAt = 0, restored = false, count = 0, names = [], missed = [], extra = [] }) {
  const parts = [checkedAt ? `Last checked ${checkedWhen(checkedAt, restored)}` : "Not checked yet"];
  if (checkedAt || count) {
    const n = count ? `${count} ${count === 1 ? "update" : "updates"} available${names.length ? `: ${names.join(", ")}` : ""}` : "everything is up to date";
    parts.push(n);
  }
  if (missed.length) parts.push(`Could not check: ${missed.join(" ")}`);
  return [...parts, ...extra].join(" · ");
}

// The first cell: see listName in list-table.js. sub: a short line (cut, the whole in its title) or a node that wraps.
function updateName(o) { return listName(o); }

// The version cell: what is installed, and under it the new one when there is one.
function updateVersion(installed, latest, words = "") {
  return el("div", { class: "list-version" }, el("span", { text: installed ?? "" }), latest || words ? el("span", { class: "list-version__new", text: words || `Latest ${latest}` }) : null);
}

// rows: [{ id, key, name (a node), extra: { <key>: node }, installed, latest, latestWords, status, actions, thId, selected }].
// extra: [{ key, label }] are the columns between the name and Version (Apps has Image). wide: more buttons on a row.
function updateTable({ caption, nameLabel = "Name", extra = [], rows, wide = false }) {
  const columns = [...extra.map((c) => ({ key: c.key, label: c.label, col: c.key === "image" ? "col-image" : "col-add" })),
    { key: "version", label: "Version", col: "col-version" }, { key: "status", label: "Status", col: "col-state" }];
  return dataListTable({ caption, nameLabel, columns, wide, rows: rows.map((r) => ({ key: r.key || r.id, thId: r.thId, name: r.name, selected: r.selected, actions: r.actions,
    cells: { ...(r.extra || {}), version: updateVersion(r.installed, r.latest, r.latestWords), status: listStatus(r.status) } })) });
}

// A tick for a row, named for a screen reader.
function updateTick(id, name, chosen, onChange, disabled = false) {
  const box = el("input", { type: "checkbox", id: `choose-${id}`, class: "updates-choose", "aria-label": `Choose ${name}`, checked: chosen.has(id), disabled });
  box.addEventListener("change", () => {
    if (box.checked) chosen.add(id); else chosen.delete(id);
    const row = box.closest("tr");  // the chosen row takes the chosen colour (the design system's data list)
    if (row) { if (box.checked) row.setAttribute("aria-selected", "true"); else row.removeAttribute("aria-selected"); }
    onChange();
  });
  return box;
}

// The selection bar: "N chosen", Update chosen and Clear. set(n, busy) says the count in a polite live region.
function updateSelectionBar({ id, onUpdate, onClear }) {
  const text = el("span", { class: "selection-bar__text", id: `${id}-text`, "aria-live": "polite", text: "0 chosen" });
  const go = el("button", { type: "button", class: "btn", id: `${id}-go`, disabled: true }, icon("circle-arrow-up"), "Update chosen");
  const clear = el("button", { type: "button", class: "btn btn--quiet", text: "Clear" });
  go.addEventListener("click", () => onUpdate(go));
  clear.addEventListener("click", onClear);
  const node = el("div", { class: "selection-bar", id, role: "region", "aria-label": "Chosen updates", hidden: true }, text, go, clear);
  return { node, set(n, busy = false) { node.hidden = !n; text.textContent = `${n} chosen`; go.disabled = busy || !n; } };
}
