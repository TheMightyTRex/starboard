// Settings home, group pages and search (DASH-777, DASH-778), and Settings by plug-in (DASH-781). One static list, /settings-registry.json, is read here and by
// starboard/shell.py (the breadcrumbs), so there is no server work for the home. Plug-ins you have added are listed from
// /api/session. The home shows the groups in three ways at once: a side menu (group, then item), cards (the important items)
// and search; every Settings page has breadcrumbs (Settings / Group / Item).

let settingsRegistry = null;

function homeItemHref(item) { return `/${item.page}`; }

// Plug-ins you have added, as Settings items (DASH-781): each sits in the group its manifest names in settings_group (plug-in
// API 1.39), or Apps and plug-ins when it names none. Read by the home, its search and Settings by plug-in on the Plug-ins page.
function pluginSettingItems(plugins) {
  return plugins.map((p) => ({ id: `plugin-${p.id}`, title: p.name, group: p.group || "apps", page: `settings-plugin.html?id=${encodeURIComponent(p.id)}`,
    important: false, advanced: false, plugin: true, owner: "plug-in", keywords: `plug-in settings ${p.id}`, icon: pluginIcon(p) }));
}

function homeWhere(reg, item) {
  const at = reg.pages[item.page.split("#")[0]];
  return at ? at[1] : "";
}

// The side menu: the home, then each group (a fold) holding its overview and its items. The group you are in is open.
function homeTree(reg, byGroup, current) {
  const tree = $("#home-tree");
  const home = el("a", { class: "side-tree__home", href: "/settings-home.html", "aria-current": !current.group && !current.q ? "page" : null },
    icon("house", 18), el("span", { text: "Settings home" }));
  const areas = reg.groups.map((g) => {
    const items = byGroup[g.id];
    const open = current.group === g.id && !window.matchMedia("(max-width: 720px)").matches;  // on a phone the page itself lists them
    const overview = el("li", {}, el("a", { href: `/settings-group.html?group=${g.id}`, "aria-current": open && !current.item ? "page" : null }, `All of ${g.title}`));
    const links = items.map((i) => el("li", {}, el("a", { href: homeItemHref(i) },
      i.title, i.advanced ? el("span", { class: "visually-hidden", text: " (more settings)" }) : null)));
    const chev = icon("chevron-right", 16);
    chev.classList.add("side-tree__chev");
    const d = el("details", { class: "side-tree__area", open: open ? "" : null },
      el("summary", {},
        el("span", { class: "side-tree__tile" }, icon(g.icon, 18)),
        el("span", { text: g.title }),
        el("span", { class: "side-tree__count", text: String(items.length) }),
        chev),
      el("ul", {}, overview, links));
    return d;
  });
  tree.replaceChildren(home, ...areas);
  window.SharedComponents?.setupSideTrees?.(tree);
}

// The cards: one for each group, with its important items and a button to the whole group. The rows are shared
// (subgrid), so every title, line, list and button of a row of cards lines up.
function homeCards(reg, byGroup) {
  return el("ul", { class: "cards settings-home__cards" }, reg.groups.map((g) => {
    const items = byGroup[g.id];
    const top = items.filter((i) => i.important);
    return el("li", { class: "card" },
      el("h2", { class: "card__title", id: `card-${g.id}`, text: g.title }),
      el("p", { class: "muted", text: g.summary }),
      el("ul", { class: "settings-home__list", "aria-labelledby": `card-${g.id}` }, top.map((i) => el("li", {}, el("a", { href: homeItemHref(i), text: i.title })))),
      el("div", { class: "card__actions" },
        el("a", { class: "btn", href: `/settings-group.html?group=${g.id}` },
          `All ${items.length} in this group`, el("span", { class: "visually-hidden", text: `: ${g.title}` }))));
  }));
}

// One row for each item: its name, the group, and where it sits today. A More settings item says so, and opening it
// from a result turns More settings on (DASH-225).
function homeRows(reg, items, showGroup) {
  const groups = Object.fromEntries(reg.groups.map((g) => [g.id, g.title]));
  return el("ul", { class: "settings-home__rows" }, items.map((i) => {
    const where = homeWhere(reg, i);
    const a = el("a", { class: "settings-home__row", href: homeItemHref(i) },
      el("span", { class: "settings-home__name" }, i.icon ? icon(i.icon, 18) : null, el("span", { text: i.title })),
      el("span", { class: "settings-home__meta muted small", text: [showGroup ? groups[i.group] : "", where && where !== i.title ? `On the ${where} page` : ""].filter(Boolean).join(" · ") }),
      i.advanced ? el("span", { class: "chip", "data-tone": "muted" }, el("span", { text: "More settings" })) : null,
      i.plugin ? el("span", { class: "chip", "data-tone": "muted" }, el("span", { text: "Plug-in" })) : null);
    if (i.advanced) a.addEventListener("click", async (e) => {
      if (config?.settings_advanced || e.ctrlKey || e.metaKey || e.shiftKey || e.button) return;
      e.preventDefault();
      try { await saveGeneral({ settings_advanced: true }); } catch (err) { problem(err.message); }
      location.assign(a.href);
    });
    return el("li", {}, a);
  }));
}

// Search over the titles, the keywords and the group names. Every word typed must match; a title match ranks first.
function homeSearch(reg, all, text) {
  const words = text.toLowerCase().split(/\s+/).filter(Boolean);
  if (!words.length) return [];
  const groups = Object.fromEntries(reg.groups.map((g) => [g.id, g.title.toLowerCase()]));
  const found = [];
  all.forEach((i, n) => {
    const title = i.title.toLowerCase(), rest = `${i.keywords} ${groups[i.group]} ${i.owner} ${homeWhere(reg, i).toLowerCase()}`.toLowerCase();
    let score = 0;
    for (const w of words) {
      if (title.startsWith(w)) score += 4;
      else if (title.split(/[^a-z0-9]+/).some((t) => t.startsWith(w))) score += 3;
      else if (title.includes(w)) score += 2;
      else if (rest.includes(w)) score += 1;
      else { score = -1; break; }
    }
    if (score > 0) found.push({ i, score, n });
  });
  return found.sort((a, b) => b.score - a.score || a.n - b.n).map((f) => f.i);
}

async function startSettingsHome() {
  const body = $("#home-body"), main = $("#home-main"), count = $("#home-count"), input = $("#home-q");
  let reg;
  try { reg = await (await fetch("/settings-registry.json")).json(); } catch { problem("Could not load the list of settings."); return; }
  settingsRegistry = reg;
  let plugins = [];
  try { plugins = (await api("/api/session")).plugins || []; } catch { /* the list is still useful without them */ }
  const all = [...reg.items, ...pluginSettingItems(plugins)];
  const byGroup = Object.fromEntries(reg.groups.map((g) => [g.id, all.filter((i) => i.group === g.id)]));
  const params = new URLSearchParams(location.search);
  const group = reg.groups.find((g) => g.id === params.get("group"));
  const onGroupPage = location.pathname.endsWith("/settings-group.html");

  if (onGroupPage) {
    const title = group ? group.title : "Group not found";
    $("#home-title").textContent = title;
    $("#home-summary").textContent = group ? group.summary : "That group is not in Settings. Choose one from the menu.";
    document.title = `${title} · Settings · Starboard`;
    const last = $(".crumbs li[aria-current]");
    if (last) last.textContent = title;
  }
  // The Level 2 strip of groups (DASH-970): the open group is the current tab.
  $$("[data-settings-groups] a").forEach((a) => { if (onGroupPage && group && a.getAttribute("href").endsWith(`group=${group.id}`)) a.setAttribute("aria-current", "page"); });
  $("[data-settings-groups]")?.dispatchEvent(new CustomEvent("tabs-change"));  // More says when it holds the open group
  homeTree(reg, byGroup, { group: group?.id, q: "" });

  const showDefault = () => {
    if (onGroupPage && group) main.replaceChildren(el("h2", { class: "visually-hidden", text: `Settings in ${group.title}` }), homeRows(reg, byGroup[group.id], false));
    else main.replaceChildren(el("h2", { class: "visually-hidden", text: "Groups" }), homeCards(reg, byGroup));
    count.textContent = "";
  };
  const run = (text) => {
    const q = text.trim();
    if (!q) { showDefault(); return; }
    const hits = homeSearch(reg, all, q);
    main.replaceChildren(el("h2", { class: "visually-hidden", text: "Search results" }),
      hits.length ? homeRows(reg, hits, true) : el("p", { class: "muted", text: "Nothing matches. Try a shorter word, such as vpn, hours or password." }));
    count.textContent = hits.length ? `${hits.length} ${hits.length === 1 ? "setting matches" : "settings match"} "${q}".` : `No settings match "${q}".`;
  };
  let timer = 0;
  input.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      run(input.value);
      const u = new URL(location.href);
      if (input.value.trim()) u.searchParams.set("q", input.value.trim()); else u.searchParams.delete("q");
      history.replaceState(null, "", u);
    }, 120);
  });
  $("#home-search").addEventListener("submit", (e) => { e.preventDefault(); clearTimeout(timer); run(input.value); });
  input.value = params.get("q") || "";
  run(input.value);
  body.removeAttribute("aria-busy");
}

// Settings by plug-in, on Settings, Plug-ins, Manage (DASH-781): every plug-in you added, the group its settings are in,
// and a link to them. The same rows as the group pages and search, so there is no second pattern.
async function pluginSettingsList(mount) {
  let reg, plugins;
  try { [reg, plugins] = await Promise.all([fetch("/settings-registry.json").then((r) => r.json()), api("/api/session").then((r) => r.plugins || [])]); }
  catch { mount.replaceChildren(); return; }
  if (!plugins.length) { mount.replaceChildren(); return; }
  mount.replaceChildren(el("section", { class: "stack-2", "aria-labelledby": "pl-by-plugin-h" },
    el("h2", { id: "pl-by-plugin-h", text: "Settings by plug-in" }),
    el("p", { class: "muted", text: "Each plug-in's settings sit in the Settings group of the job they do. Search on the Settings home finds them too." }),
    homeRows(reg, pluginSettingItems(plugins), true)));
}

if ($("#home-body")) {
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", startSettingsHome, { once: true });
  else startSettingsHome();
}
