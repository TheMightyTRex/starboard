// Downloads, Recently finished (DASH-676): what your apps imported in the last 31 days, newest first, as the design
// system's data list, with three filters: when it finished, the type of download and the app it came from. Starboard
// reads each app's history once (kept for 5 minutes); the filters work on that answer, so nothing reloads. This is the
// list that "Finished this week" on the Queue page used to hold.

const TIMES = [["day", "Today"], ["week", "Last 7 days"], ["month", "Last 30 days"], ["all", "All"]];
const KINDS = { film: ["Film", "Films"], series: ["Series", "Series"], music: ["Music", "Music"], book: ["Book", "Books"] };
const finishedState = { time: "week", kind: "", app: "", items: [], links: new Map(), perApp: 100, days: 31 };

function startsAfter(range) {
  const now = new Date();
  if (range === "day") return new Date(now.getFullYear(), now.getMonth(), now.getDate());
  if (range === "week") return new Date(now.getTime() - 7 * 864e5);
  if (range === "month") return new Date(now.getTime() - 30 * 864e5);
  return new Date(0);
}

const finishedWhen = (iso) => new Date(iso).toLocaleString("en-GB", { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

// The items that pass every filter except the one named (so each choice's count says what choosing it would show).
function finishedMatching(skip = "") {
  const s = finishedState;
  const from = startsAfter(s.time);
  return s.items.filter((i) => (skip === "time" || new Date(i.when) >= from) && (skip === "kind" || !s.kind || i.kind === s.kind) && (skip === "app" || !s.app || i.service_name === s.app));
}

function finishedFilters() {
  const s = finishedState;
  const box = $("#finished-filters");
  const kinds = Object.keys(KINDS).filter((k) => s.items.some((i) => i.kind === k));
  const apps = [...new Set(s.items.map((i) => i.service_name))].sort();
  const time = segmentedFilter({ name: "finished-time", label: "Finished", value: s.time, options: TIMES.map(([v, w]) => [v, w]),
    onChange: (v) => { s.time = v; finishedDraw(true); } });
  const parts = [time];
  if (kinds.length > 1) {
    parts.push(segmentedFilter({ name: "finished-kind", label: "Type of download", value: s.kind,
      options: [["", "All types"], ...kinds.map((k) => [k, KINDS[k][1]])], onChange: (v) => { s.kind = v; finishedDraw(true); } }));
  }
  if (apps.length > 1) {
    const pick = el("select", { class: "select", id: "finished-app" }, [el("option", { value: "", text: "All apps" }), ...apps.map((a) => el("option", { value: a, text: a, selected: a === s.app }))]);
    pick.addEventListener("change", () => { s.app = pick.value; finishedDraw(true); });
    parts.push(el("div", { class: "field" }, el("label", { for: "finished-app", text: "App" }), pick));
  }
  box.replaceChildren(...parts);
}

// Counts are written into the choices' words again after each change; the controls stay, so focus stays where it was.
function finishedCounts() {
  const set = (name, counts) => document.querySelectorAll(`[data-filter="${name}"] label span`).forEach((span, at) => {
    span.dataset.base ??= span.textContent;
    span.textContent = `${span.dataset.base} ${counts[at].toLocaleString("en-GB")}`;
  });
  const s = finishedState;
  set("finished-time", TIMES.map(([v]) => finishedMatching("time").filter((i) => new Date(i.when) >= startsAfter(v)).length));
  const kinds = [...document.querySelectorAll('[data-filter="finished-kind"] input')].map((n) => n.value);
  set("finished-kind", kinds.map((k) => finishedMatching("kind").filter((i) => !k || i.kind === k).length));
}

function finishedDraw(announceIt = false) {
  const s = finishedState;
  const rows = finishedMatching();
  finishedCounts();
  const range = TIMES.find(([v]) => v === s.time)[1].toLowerCase();
  const full = s.items.filter((i) => i.service_name && s.items.filter((x) => x.service_name === i.service_name).length >= s.perApp).map((i) => i.service_name);
  const said = rows.length
    ? `${rows.length.toLocaleString("en-GB")} finished${s.time === "all" ? ` in the last ${s.days} days` : s.time === "day" ? " today" : `, ${range}`}${s.kind ? `, ${KINDS[s.kind][1].toLowerCase()} only` : ""}${s.app ? `, from ${s.app}` : ""}.`
    : "Nothing matches these choices.";
  $("#finished-summary").textContent = said + ([...new Set(full)].length ? ` Starboard reads the newest ${s.perApp} from ${[...new Set(full)].join(" and ")}, so older ones are not listed.` : "");
  const holder = $("#finished-list");
  if (!rows.length) {
    holder.replaceChildren(emptyState(s.items.length ? "Nothing finished in that time" : "Nothing has finished yet",
      s.items.length ? "Choose a longer time, or all types and apps." : `When an app finishes a download it is listed here, for the last ${s.days} days.`));
  } else {
    holder.replaceChildren(dataListTable({ caption: "Finished downloads, newest first", nameLabel: "Title",
      columns: [{ key: "type", label: "Type", col: "col-version" }, { key: "app", label: "App", col: "col-label" }, { key: "when", label: "Finished", col: "col-label" }],
      single: true,
      rows: rows.map((i, n) => ({ key: n, name: listName({ name: i.title || "Untitled", sub: [i.detail, i.quality].filter(Boolean).join(" · ") || null }),
        cells: { type: KINDS[i.kind]?.[0] || "Other", app: i.service_name, when: finishedWhen(i.when) },
        actions: s.links.get(i.service_name) ? el("a", { class: "btn btn--compact", href: `${reachableUrl(s.links.get(i.service_name))}/activity/history`, target: "_blank", rel: "noopener" },
          "History", el("span", { class: "visually-hidden", text: ` for ${i.title || "this download"} in ${i.service_name}, opens in a new tab` })) : null })) }));
  }
  if (announceIt) announce(said);
}

startPage().then(async () => {
  const holder = $("#finished-list");
  try {
    const [data, cfg] = await Promise.all([api("/api/finished"), api("/api/config").catch(() => ({ services: [] }))]);
    const s = finishedState;
    s.items = data.items;
    s.perApp = data.per_app;
    s.days = data.days;
    s.links = new Map(cfg.services.filter((x) => x.link).map((x) => [x.name, x.link]));
    $("#finished-errors").replaceChildren(...data.errors.map((e) => notice("warning", "An app did not answer", e.message)));
    holder.removeAttribute("aria-busy");
    if (!data.apps.length) {
      $("#finished-summary").textContent = "Nothing to read yet.";
      holder.replaceChildren(emptyState("No app to read finished downloads from", "Starboard lists what Sonarr, Radarr, Lidarr and Readarr (or Reelix) finished.",
        el("a", { class: "btn", href: "/install-apps.html" }, "Add an app")));
      return;
    }
    $("#finished-toolbar").hidden = false;
    finishedFilters();
    finishedDraw();
  } catch (e) {
    holder.removeAttribute("aria-busy");
    $("#finished-summary").textContent = "The list could not be read.";
    holder.replaceChildren(notice("danger", "Could not read what finished", e.message));
  }
});
