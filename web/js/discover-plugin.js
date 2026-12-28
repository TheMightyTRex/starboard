// A Discover page a plug-in adds (DASH-840, plug-in API 1.29): a search box, the plug-in's views (items as rows of covers, or groups
// such as categories, authors or series that open into items), pages of results, and Add, which Starboard sends to Reelix. Starboard
// draws everything from the plug-in's answers; the covers come through Starboard from the hosts the plug-in's manifest names.

const P = document.querySelector("[data-plugin-discover]");
let page = null;        // the plug-in's page: { plugin, label, views, search, ... }
let state = { view: "", q: "", key: "", n: 1, toggles: new Set() };   // toggles: the ticks that are on (kept while the page is open, never stored)
let viewBox = null;     // the Show control
let token = 0;          // an older answer never replaces a newer one

function pCard(c) {
  let side;
  const add = el("button", { type: "button", class: "btn btn--compact" }, icon("plus"), "Add", el("span", { class: "visually-hidden", text: ` ${c.title}` }));
  add.addEventListener("click", async () => {
    add.disabled = true;
    try {
      const out = await api(`/api/plugin-discover/${encodeURIComponent(page.plugin)}/add`, { method: "POST", body: { id: c.id } });
      side.replaceChildren(chip("ok", out.done));
      announce(`${c.title}: ${out.done}`);
    } catch (e) {
      add.disabled = false;
      announce(`${c.title} was not added: ${e.message}`);
      side.append(el("p", { class: "small muted", role: "alert", text: e.message }));
    }
  });
  side = el("div", { class: "discover-card__action" }, add);
  // Links on the item (API 1.40), such as its author: each opens a view or a search in place of the list.
  const links = (c.links || []).length ? el("div", { class: "discover-card__links" }, c.links.map((l) => {
    const b = el("button", { type: "button", class: "btn btn--quiet btn--compact" }, l.label, el("span", { class: "visually-hidden", text: ` (opens ${l.view === "search" ? "search results" : page.views.find((v) => v.id === l.view)?.label || "a list"}, from ${c.title})` }));
    b.addEventListener("click", () => openLink(l));
    return b;
  })) : null;
  const title = c.link ? el("a", { href: c.link, target: "_blank", rel: "noopener noreferrer" }, c.title, el("span", { class: "visually-hidden", text: " (opens in a new tab)" })) : c.title;
  return el("li", { class: "discover-card" }, smallCover(c.image, c.title, "cover discover-card__cover"),
    el("h3", { class: "discover-card__title" }, title),
    el("p", { class: "discover-card__meta", text: c.detail || "" }),
    c.extra ? el("p", { class: "discover-card__meta small muted", text: c.extra }) : null, links, side);
}

// A link on an item: replace the list with the view or search it names, and move focus to the results heading.
function openLink(l) {
  const search = l.view === "search";
  state.q = search ? l.q : "";
  state.key = search ? "" : l.key || "";
  if (!search) {
    state.view = l.view;
    const r = viewBox?.querySelector(`input[value="${l.view}"]`);
    if (r) r.checked = true;
  }
  const box = $("#pd-q");
  if (box) box.value = search ? l.q : "";
  state.n = 1;
  show(true);
}

function ticks() {
  if (!page.toggles?.length) return null;
  return el("div", { class: "pd-toggles", role: "group", "aria-label": "Only show" }, page.toggles.map((t) => {
    const box = el("input", { type: "checkbox", id: `pd-tick-${t.id}`, checked: state.toggles.has(t.id) });
    box.addEventListener("change", () => {
      box.checked ? state.toggles.add(t.id) : state.toggles.delete(t.id);
      state.n = 1;
      show(false);   // focus stays on the tick; the count is announced
    });
    return el("label", { class: "check", for: box.id }, box, el("span", { class: "check__text", text: t.label }));
  }));
}

function pager(got) {
  if (got.pages < 2) return null;
  const go = (n) => { state.n = n; show(true); };
  const prev = el("button", { type: "button", class: "btn btn--quiet", disabled: got.page <= 1 }, icon("chevron-left"), "Previous");
  const next = el("button", { type: "button", class: "btn btn--quiet", disabled: got.page >= got.pages }, "Next", icon("chevron-right"));
  prev.addEventListener("click", () => go(got.page - 1));
  next.addEventListener("click", () => go(got.page + 1));
  return el("nav", { class: "toolbar__row", "aria-label": "Pages" }, prev, el("span", { class: "small muted", text: `Page ${got.page} of ${got.pages.toLocaleString("en-GB")}` }), next);
}

async function show(focusResults = false) {
  const mine = ++token;
  const out = $("#pd-results");
  out.setAttribute("aria-busy", "true");
  let got;
  try {
    got = await api(`/api/plugin-discover/${encodeURIComponent(page.plugin)}/view`, { method: "POST", body: { view: state.q ? "search" : state.view, q: state.q, key: state.key, page: state.n, toggles: [...state.toggles] } });
  } catch (e) {
    if (mine !== token) return;
    out.replaceChildren(notice("danger", `${page.label} did not answer`, e.message));
    out.removeAttribute("aria-busy");
    return;
  }
  if (mine !== token) return;
  const where = state.q ? `Found for “${state.q}”` : state.key ? state.key : page.views.find((v) => v.id === state.view)?.label || page.label;
  const head = el("h2", { id: "pd-results-h", tabindex: "-1", text: where });
  const back = state.key ? el("button", { type: "button", class: "btn btn--quiet" }, icon("chevron-left"), "Back to the list") : null;
  back?.addEventListener("click", () => { state.key = ""; state.n = 1; show(true); });
  let body;
  if (got.kind === "entries") {
    const list = el("ul", { class: "filter-chips pd-groups", "aria-labelledby": "pd-results-h" });
    for (const e of got.entries) {
      const b = el("button", { type: "button", class: "filter-chip" }, `${e.label} `, el("span", { class: "muted", text: e.count.toLocaleString("en-GB") }));
      b.addEventListener("click", () => { state.key = e.key; state.n = 1; show(true); });
      list.append(el("li", {}, b));
    }
    body = got.entries.length ? list : emptyState("Nothing here yet", got.note || "The plug-in has nothing in this list.");
  } else {
    body = got.items.length ? el("ul", { class: "discover-shelf discover-shelf--wrap", "aria-labelledby": "pd-results-h" }, got.items.map(pCard))
      : emptyState(state.q ? "Nothing found" : "Nothing here yet", got.note || (state.q ? "Try other words." : "The plug-in has nothing to show."));
  }
  out.replaceChildren(...[back, head, got.total ? el("p", { class: "small muted", text: `${got.total.toLocaleString("en-GB")} ${got.total === 1 ? "result" : "results"}` }) : null, body, pager(got)].filter(Boolean));
  out.removeAttribute("aria-busy");
  announce(got.kind === "entries" ? `${got.entries.length} shown` : `${got.items.length} shown of ${got.total}`);
  if (focusResults) $("#pd-results-h")?.focus();
}

function draw() {
  viewBox = segmentedFilter({ name: "pd-view", label: "Show", value: state.view,
    options: page.views.map((v) => [v.id, v.label]), onChange: (v) => { state.view = v; state.q = ""; state.key = ""; state.n = 1; const q = $("#pd-q"); if (q) q.value = ""; show(true); } });
  const views = viewBox;
  const form = page.search ? el("form", { class: "radio-search", role: "search", "aria-label": `Search ${page.label}` },
    el("div", { class: "field" }, el("label", { for: "pd-q", text: `Search ${page.label}` }),
      el("div", { class: "search-field" }, el("input", { class: "input", id: "pd-q", type: "search", autocomplete: "off", placeholder: "A title, an author or a series" }),
        el("button", { type: "submit", class: "btn btn--primary" }, icon("search"), "Search")))) : null;
  form?.addEventListener("submit", (e) => {
    e.preventDefault();
    const words = $("#pd-q").value.trim();
    if (words.length < 2) { problem("Type at least 2 letters to search for", $("#pd-q")); return; }
    state.q = words; state.key = ""; state.n = 1; show(true);
  });
  $("#pd-body").replaceChildren(...[form, el("div", { class: "toolbar" }, el("div", { class: "toolbar__row" }, views, ticks())), el("div", { id: "pd-results" })].filter(Boolean));
  $("#pd-body").removeAttribute("aria-busy");
  show(false);
}

startPage().then(async (s) => {
  if (!s || !P) return;
  const want = new URLSearchParams(location.search).get("plugin");
  let list = [];
  try { list = (await api("/api/plugin-discover")).pages; } catch (e) { $("#pd-body").replaceChildren(notice("danger", "This page did not load", e.message)); return; }
  page = list.find((p) => p.plugin === want) || (list.length === 1 ? list[0] : null);
  if (!page) {
    $("#pd-title").textContent = "Plug-in pages";
    $("#pd-body").replaceChildren(list.length
      ? el("ul", { class: "rows" }, list.map((p) => el("li", {}, el("a", { href: `/discover-plugin.html?plugin=${encodeURIComponent(p.plugin)}`, text: p.label }))))
      : emptyState("No plug-in pages", "A plug-in that adds a Discover page shows here once it is turned on, in Settings, Plug-ins."));
    $("#pd-body").removeAttribute("aria-busy");
    return;
  }
  document.title = `${page.label} · Discover · Starboard`;
  $("#pd-title").textContent = page.label;
  $("#pd-summary").textContent = page.summary || `From the plug-in ${page.name}.`;
  state.view = page.views[0].id;
  draw();
});
