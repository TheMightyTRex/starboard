// All wanted (DASH-759, 12 December 2026): a card for each type (how many are wanted, when it was last searched, what the
// last run did, and Search again), then the three searched longest ago in each type, with Search again on each row.
// One request when the page opens (the server asks Reelix once a type, cached for a minute). Search again for
// everything is find-wanted.js's counted, limited run over every type, with the 100 shared fairly. Search all (search-all.js)
// has no limit and shows its results in a slide-out.

// The wanted item each type counts, as Wanted and Reelix name it; the rest (words, icon, page) is from media-types.js.
const AW_ITEM = { films: ["Film", "movie"], tv: ["Episode", "episode"], music: ["Album", "album"], books: ["Book", "ebook"],
  audiobooks: ["Audiobook", "audiobook"], radio: ["Radio show", ""] };
const AW_TYPE = Object.fromEntries(["films", "tv", "music", "books", "audiobooks", "radio"].map((id) => {
  const t = mediaType(id);
  return [id, { label: t.area, icon: t.icon, tag: AW_ITEM[id][0], kind: AW_ITEM[id][1], page: t.wanted || t.page }];
}));
const awCount = (n, [one, many]) => `${n.toLocaleString("en-GB")} ${n === 1 ? one : many}`;

// "Today at 08:30", "Yesterday at 22:10", "9 Dec at 22:10" (with the year when it is not this year), "Never".
function awWhen(ts) {
  if (!ts) return "Never";
  const d = new Date(ts * 1000), now = new Date();
  const time = formatWhen(d, "time");
  const days = Math.round((new Date(now.toDateString()) - new Date(d.toDateString())) / 86400000);
  if (days === 0) return `Today at ${time}`;
  if (days === 1) return `Yesterday at ${time}`;
  return `${formatWhen(d, "day")} at ${time}`;
}
const awDay = (ts) => formatWhen(ts * 1000, "day");

function awLastTime(run) {
  if (!run) return "No search yet.";
  if (run.state === "failed") return `The search stopped: ${String(run.said || "Reelix did not answer").replace(/\.$/, "")}.`;
  if (run.state === "stopped") return `Stopped after ${run.searched} of ${run.total}.`;
  return `Searched ${run.searched.toLocaleString("en-GB")}.${run.sent == null ? "" : ` Reelix sent ${run.sent.toLocaleString("en-GB")} to the download app.`}`;
}

const awTag = (tab) => el("span", { class: "tag tag--type" }, icon(AW_TYPE[tab].icon, 14), AW_TYPE[tab].tag);

// When one artist or author makes up most of a list (a followed "Various Artists" wants thousands of albums).
function awMostBy(t) {
  const m = t.most_by;
  if (!m) return null;
  const words = el("span", { class: "chip", "data-tone": "warning" }, icon("triangle-alert", 14), el("span", { text: `About ${m.about.toLocaleString("en-GB")} by ${m.who}` }));
  if (t.tab !== "music" || !m.who_id) return el("p", { class: "type-card__note" }, words);
  const stop = el("button", { type: "button", class: "btn btn--quiet btn--compact" }, `Stop following ${m.who}`);
  stop.addEventListener("click", async () => {
    const ok = await confirmDialog({ title: `Stop following ${m.who}?`, confirm: "Stop following",
      message: `Reelix stops searching for the albums by ${m.who}, so they leave the Wanted lists. Nothing is deleted, and you can follow the artist again in the Library.` });
    if (!ok) return;
    stop.disabled = true;
    try {
      toast((await api("/api/library/act?tab=music", { method: "POST", body: { id: m.who_id, action: "unfollow" } })).said);
      await awLoad();
      $("#type-cards [data-tab=music] button")?.focus();
    } catch (e) { problem(e.message, stop); stop.disabled = false; }
  });
  return el("p", { class: "type-card__note" }, words, " ", stop);
}

function awCard(t) {
  const T = AW_TYPE[t.tab];
  const n = t.wanted;
  const unit = t.tab === "radio" ? ["episode", "episodes"] : t.noun;
  const facts = el("dl", { class: "type-card__facts" }, el("dt", { text: "Last searched" }), el("dd", { text: awWhen(t.last_searched) }),
    el("dt", { text: "Last time" }), el("dd", { text: awLastTime(t.last_run) }));
  let foot, all = null;
  if (t.error) foot = el("p", { class: "card__meta small muted", text: t.error });
  else if (!n) foot = el("p", { class: "card__meta small muted", text: "Nothing is wanted." });
  else {
    const what = t.tab === "radio" ? awCount(t.shows || 0, ["show", "shows"]) : n > 100 ? `100 of ${n.toLocaleString("en-GB")}` : n.toLocaleString("en-GB");
    const b = el("button", { type: "button", class: "btn", "data-find-all": t.tab }, icon("search"), `Search again (${what})`,
      el("span", { class: "visually-hidden", text: ` for ${t.tab === "radio" ? "radio" : t.noun[1]}` }));
    b.addEventListener("click", () => findAllWanted(t.tab, b));
    // Search all (DASH-1050): past 100 the card also offers every one, with a warning first.
    foot = el("div", { class: "card__actions" }, b);
    // Like Stop following, it sits above the foot, so the Search again buttons of a row still line up.
    if (n > 100 && t.tab !== "radio") {
      const every = el("button", { type: "button", class: "btn btn--quiet btn--compact", "data-search-all": t.tab }, icon("list-checks"), `Search all (${n.toLocaleString("en-GB")})`,
        el("span", { class: "visually-hidden", text: ` for ${t.noun[1]}` }));
      every.addEventListener("click", () => searchAll(t.tab, every));
      all = el("p", { class: "type-card__note" }, every);
    }
  }
  return el("li", { class: "card", "data-tab": t.tab },
    el("h3", { class: "type-card__title", id: `card-${t.tab}` }, icon(T.icon), T.label),
    el("div", { class: "type-card__count", text: n == null ? "Not known" : awCount(n, unit) }),
    facts, awMostBy(t), all, foot);
}

function awRow(tab, w) {
  const name = w.detail ? `${w.title}, ${w.detail}` : w.title;
  const words = w.year ? `${w.title} (${w.year})` : w.title;
  const when = w.searched_at ? `Searched ${awDay(w.searched_at)}` : "Never searched";
  const meta = el("div", { class: "row__meta" }, awTag(tab), [w.detail, when].filter(Boolean).join(" · "));
  const b = el("button", { type: "button", class: "btn btn--quiet btn--compact" }, icon("search"), "Search again", el("span", { class: "visually-hidden", text: ` for ${name}` }));
  b.addEventListener("click", async () => {
    b.disabled = true;
    try {
      const r = await api("/api/wanted/search", { method: "POST", body: { which: "missing", kind: AW_TYPE[tab].kind, ids: [w.id] } });
      // The row says it was searched, with focus on that, and the result is said once (no toast repeating it).
      const done = chip("Searched now", "success");
      done.setAttribute("tabindex", "-1");
      b.replaceWith(done);
      done.focus();
      announce(r.said);
    } catch (e) { problem(e.message, b); b.disabled = false; }
  });
  return el("li", { class: "row row--no-lead wanted-row" },
    el("div", {}, el("h4", { class: "row__title" }, w.href ? el("a", { href: w.href, text: words }) : words), meta),
    el("div", { class: "row__side" }, b));
}

function awOldest(types) {
  const groups = types.filter((t) => t.oldest?.length).map((t) => {
    const T = AW_TYPE[t.tab];
    return el("section", { class: "type-group", "aria-labelledby": `old-${t.tab}` },
      el("div", { class: "type-group__head" }, el("h3", { id: `old-${t.tab}` }, icon(T.icon), T.label, " ",
        el("span", { class: "muted", text: `(${t.wanted.toLocaleString("en-GB")})` }))),
      el("ul", { class: "rows" }, t.oldest.map((w) => awRow(t.tab, w))),
      el("p", { class: "type-group__more" }, el("a", { href: `/${T.page}`, text: `All ${t.wanted.toLocaleString("en-GB")} on Wanted, ${T.label}` })));
  });
  // The ones never searched come first: the type whose oldest was searched longest ago leads.
  $("#oldest").replaceChildren(...(groups.length ? groups : [el("p", { class: "muted", text: "Nothing is wanted." })]));
}

async function awLoad() {
  let s;
  try { s = await api("/api/find-wanted?summary=1"); }
  catch (e) { $("#type-cards").replaceChildren(el("li", {}, notice("danger", "Reelix could not be asked", e.message))); return; }
  const known = s.types.filter((t) => t.wanted != null);
  const total = known.reduce((n, t) => n + t.wanted, 0);
  $("#all-summary").textContent = `${total.toLocaleString("en-GB")} wanted in ${known.filter((t) => t.wanted).length} types. Reelix follows these but does not have them yet.`;
  $("#type-cards").replaceChildren(...s.types.map(awCard));
  const order = [...s.types].sort((a, b) => (a.oldest?.[0]?.searched_at || 0) - (b.oldest?.[0]?.searched_at || 0));
  awOldest(order);
  $("#search-everything").disabled = !total;
  $("#search-all").disabled = !total;
  return s;
}

startPage().then(async () => {
  const all = $("#search-everything");
  all.addEventListener("click", () => findAllWanted("all", all));
  $("#search-all").addEventListener("click", (e) => searchAll("all", e.currentTarget));
  window.findDone = () => awLoad();  // the cards and rows say what the run did as soon as it ends
  const s = await awLoad();
  // A Search all that is still going here has no window to show it (its page was left): it is stopped and its results freed.
  if (s?.run?.everything) { if (s.run.state === "running") api("/api/find-wanted", { method: "POST", body: { action: "discard" } }).catch(() => {}); }
  else if (s?.run?.state === "running") findShow(s.run.tab, all, s.run);
});
