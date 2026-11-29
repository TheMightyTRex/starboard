// The one table builder for every list that is a table (owner, 28 November 2026): the design system's data list,
// .table.table--fixed.table--list in .table-wrap[data-stack] (docs/LIBRARY.md, Data lists). The first cell is the row heading
// (use listName: name, sub = one short line cut with its whole in the title, more = chips or words that wrap), then one cell for each column, then the actions at the right, every button the compact height.
// columns: [{ key, label, col }] where col is a column class from the documented set (col-state, col-version, col-add...).
// wide: more buttons on a row (col-actions--wide); single: one button (col-action).
// rows: [{ key, thId, name (a node), cells: { <key>: node or text }, actions (nodes), selected }].
// Loaded by every page that draws such a list, before the script that calls it.

function listName({ tick = null, picture = null, name, href = "", sub = null, more = null, id = "", spacer = false }) {
  const main = href ? el("a", { href, text: name, class: "list-name__main", ...(id ? { id } : {}) }) : el("strong", { text: name, class: "list-name__main", ...(id ? { id } : {}) });
  const second = typeof sub === "string" ? el("span", { class: "list-name__sub", title: sub, text: sub }) : sub ? el("div", { class: "list-name__sub list-name__sub--wrap" }, sub) : null;
  const third = more ? el("div", { class: "list-name__sub list-name__sub--wrap" }, more) : null;  // words that wrap: what it replaces, chips, a warning
  return el("div", { class: "list-name" }, tick || (spacer ? el("span", { class: "list-name__tick", "aria-hidden": "true" }) : null), picture,
    el("div", { class: "list-name__text" }, main, second, third));
}

function listStatus(...nodes) { return el("div", { class: "list-status" }, nodes.flat().filter(Boolean)); }

function dataListTable({ caption, nameLabel = "Name", columns = [], rows, wide = false, single = false, summary = false }) {
  const cols = ["col-name", ...columns.map((c) => c.col || ""), single ? "col-action" : wide ? "col-actions--wide" : "col-actions"];
  return el("div", { class: "table-wrap", "data-stack": true },
    el("table", { class: `table table--fixed table--list${summary ? " table--summary" : ""}` },
      el("caption", { class: "visually-hidden", text: caption }),
      el("colgroup", {}, cols.map((c) => el("col", { class: c }))),
      el("thead", {}, el("tr", {}, [nameLabel, ...columns.map((c) => c.label)].map((h) => el("th", { scope: "col", text: h })),
        el("th", { scope: "col" }, el("span", { class: "visually-hidden", text: "Actions" })))),
      el("tbody", {}, rows.map((r) => el("tr", { "data-key": r.key, ...(r.selected ? { "aria-selected": "true" } : {}) },
        el("th", { scope: "row", "data-label": nameLabel, ...(r.thId ? { id: r.thId, tabindex: "-1" } : {}) }, r.name),
        ...columns.map((c) => el("td", { "data-label": c.label }, r.cells?.[c.key] ?? "")),
        el("td", { class: "list-actions" }, el("div", { class: "list-actions__row" }, [].concat(r.actions || []).filter(Boolean))))))));
}
