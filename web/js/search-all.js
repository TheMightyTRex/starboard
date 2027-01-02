// Search all (DASH-1050, 2 January 2027; owner: "an option for Search all, not limited to 100, with a warning that it may hit
// the api limit of the app ... a results page shown, with the waiting animation while it searches ... if they leave the page
// it does not keep the results, it is only when the modal is open").
// Press Search all on All wanted: a warning says what it costs (Cancel or Search all), then a slide-out opens with the
// waiting mark, a bar and "Searching 120 of 840" in a polite live region, and a Stop button. When it ends it lists what was
// found, what was searched with nothing found yet, what Reelix was already searching, what failed and why (a request limit
// says so), and what was not reached. The run and its results live in Starboard's memory only while the slide-out is open
// (starboard/find_wanted.py): closing it stops the search (after asking while it runs) and frees the results; so does leaving
// the page. Nothing is saved, and the slide-out asks for an update only while it is open and the tab is showing (every 5 s).

const SA_OUTCOMES = [["found", "Found", "Reelix sent these to the download app."], ["searched", "Nothing found yet", "Reelix keeps searching while they are wanted."],
  ["busy", "Already searching", "Reelix was already searching for these."], ["failed", "Failed", ""], ["skipped", "Not searched", ""]];
const saNum = (n) => n.toLocaleString("en-GB");

function saTime(minutes) {
  if (minutes < 60) return minutes <= 1 ? "about a minute" : `about ${minutes} minutes`;
  const h = Math.floor(minutes / 60), m = minutes % 60;
  return `about ${h} ${h === 1 ? "hour" : "hours"}${m ? ` ${m} minutes` : ""}`;
}

async function searchAll(tab, button) {
  button.disabled = true; button.setAttribute("aria-busy", "true");
  let plan;
  try { plan = await api(`/api/find-wanted?tab=${tab}&everything=1`); }
  catch (e) { problem(e.message, button); return; }
  finally { button.disabled = false; button.removeAttribute("aria-busy"); button.focus(); }  // a disabled button loses focus: give it back
  if (plan.run?.state === "running") { toast("A search is running already. Wait for it to end, or stop it first."); return; }
  if (!plan.to_search) {
    const said = plan.wanted ? `Everything wanted was searched for in the last day (${plan.left_out} left out)` : "Nothing is wanted";
    announce(said); toast(said); return;
  }
  if (plan.rest > 0) { toast(`The last search finished a moment ago. Try again in ${Math.max(1, Math.round(plan.rest / 60))} minutes.`); return; }
  const n = (x) => el("td", { class: "numeric", text: saNum(x) });
  const table = plan.types ? el("div", { class: "table-wrap", tabindex: "0", role: "region", "aria-label": "What this search covers" }, el("table", { class: "table" },
    el("caption", { class: "visually-hidden", text: "What this search covers" }),
    el("thead", {}, el("tr", {}, ["Type", "Wanted", "Left out", "Searched now"].map((h, i) => el("th", { scope: "col", class: i ? "numeric" : "", text: h })))),
    el("tbody", {}, plan.types.filter((x) => x.wanted).map((x) => el("tr", {}, el("th", { scope: "row", text: FIND_TYPE[x.tab] }), n(x.wanted), n(x.left_out), n(x.to_search)))),
    el("tfoot", {}, el("tr", {}, el("th", { scope: "row", text: "Total" }), n(plan.wanted), n(plan.left_out), n(plan.to_search))))) : null;
  const noun = plan.to_search === 1 ? plan.noun[0] : plan.noun[1];
  const ok = await confirmDialog({
    title: `Search all ${saNum(plan.to_search)} wanted ${tab === "all" ? "items" : noun}?`, confirm: `Search all ${saNum(plan.to_search)}`, alert: true,
    message: el("div", { class: "stack-2" },
      notice("warning", "This may reach a request limit", "Searching everything sends many requests to Reelix and the sites it asks. An app or site may say it is too busy. Starboard then waits as long as it asks, and stops if it keeps asking."),
      el("p", { text: "Reelix searches its sites for each one and sends the best match to your download app. There is no limit of 100." }),
      table,
      el("ul", {}, [
        `Starboard asks for ${plan.group} at a time, with one minute between groups. This takes ${saTime(plan.minutes)}.`,
        plan.left_out ? `${saNum(plan.left_out)} searched in the last day are left out.` : "",
        "A progress window shows the results. Stop ends the search at any time.",
        "If you close the window or leave this page, the search stops and the results are not kept.",
      ].filter(Boolean).map((t) => el("li", { text: t })))) });
  if (!ok) return;
  try { const r = await api("/api/find-wanted", { method: "POST", body: { tab, everything: true } }); saPanel(tab, r.run, button); }
  catch (e) { problem(e.message, button); }
}

function saPanel(tab, first, opener) {
  let timer = null, closing = false, ended = false, lastText = "";
  const live = el("p", { id: "sa-status", role: "status", "aria-live": "polite", "aria-atomic": "true" });
  const bar = SharedComponents.progress({ label: "Searched", value: 0 });
  const waiting = SharedComponents.wait("Searching. This can take a while.");
  const counts = el("p", { class: "small muted", id: "sa-counts" });
  const slow = el("div", { id: "sa-slow", hidden: true });
  const results = el("div", { class: "stack-4", id: "sa-results" });
  const note = el("p", { class: "small muted", text: "Closing this window stops the search. The results are not kept." });
  const stop = el("button", { type: "button", class: "btn" }, icon("pause"), "Stop");
  const panel = sidePanel({ title: "Search all", wide: true, opener, body: [live, bar, waiting, slow, counts, results, note], foot: [stop],
    canClose: () => { if (closing || ended) return true; askClose(); return false; },
    onClose: () => {
      clearInterval(timer);
      document.removeEventListener("visibilitychange", onVisible);
      window.removeEventListener("pagehide", onHide);
      api("/api/find-wanted", { method: "POST", body: { action: "discard" } }).catch(() => {});  // free the run and its results
      window.awLoad?.();  // the cards say what was searched
    } });
  function askClose() {
    // Asked after this key press ends: the Escape that opened the question would otherwise close it again at once.
    setTimeout(() => confirmDialog({ title: "Stop the search and close?", confirm: "Stop and close", careful: true,
      message: "The search stops after the group it is on. The results are not kept." })
      .then((yes) => { if (yes) { closing = true; panel.close(); } }), 0);
  }
  const onHide = () => fetch("/api/find-wanted", { method: "POST", keepalive: true, credentials: "same-origin",
    headers: { "X-Starboard": "1", "Content-Type": "application/json" }, body: JSON.stringify({ action: "discard" }) });
  const onVisible = () => { if (!document.hidden && !ended) tick(); };
  window.addEventListener("pagehide", onHide);
  document.addEventListener("visibilitychange", onVisible);
  stop.addEventListener("click", () => {
    stop.disabled = true;
    api("/api/find-wanted", { method: "POST", body: { action: "stop" } }).catch(() => {});
    live.textContent = lastText = "Stopping after this group";
  });

  const say = (text) => { if (text !== lastText) { live.textContent = text; lastText = text; } };
  const draw = (run) => {
    const total = run.total || 0, done = run.searched || 0, c = run.counts || {};
    if (run.state === "running") {
      SharedComponents.setProgress(bar, total ? (100 * done) / total : 0, `Searched ${saNum(done)} of ${saNum(total)}`);
      say(`Searching ${saNum(done)} of ${saNum(total)}${run.backoff ? ". Waiting, because an app said it was too busy" : ""}`);
      counts.textContent = [`Sent to search ${saNum((c.searched || 0) + (c.found || 0))}`, c.busy ? `Already searching ${saNum(c.busy)}` : "", c.failed ? `Failed ${saNum(c.failed)}` : ""].filter(Boolean).join(" · ");
      slow.hidden = !run.backoff;
      if (run.backoff) slow.replaceChildren(notice("warning", "An app said it was too busy", `Starboard is waiting ${saNum(run.next_in ?? run.backoff)} seconds, as it asked, then tries again. It stops if the app keeps asking.`));
      return false;
    }
    ended = true;
    clearInterval(timer);
    const state = run.state, all = run.results || [];
    const by = Object.fromEntries(SA_OUTCOMES.map(([k]) => [k, all.filter((r) => r.outcome === k)]));
    const limit = state === "stopped" && run.limit;
    const title = !state || state === "cancelled" ? "The search has ended" : state === "failed" ? "The search stopped" : limit ? "Stopped at the request limit"
      : state === "stopped" ? `Stopped after ${saNum(done)} of ${saNum(total)}` : `Searched ${saNum(total)}`;
    const body = state === "failed" || limit ? `${(run.said || "Reelix did not answer").replace(/\.$/, "")}. Nothing else changed. Wait a while, then select Search all to carry on with the rest.`
      : state === "stopped" && run.said ? run.said : !state || state === "cancelled" ? "Its results are no longer kept." : "Reelix sends what it finds to your download app.";
    const words = SA_OUTCOMES.filter(([k]) => by[k].length).map(([k, label]) => `${label}: ${saNum(by[k].length)}.`).join(" ");
    const tone = state === "failed" ? "danger" : limit || state === "stopped" ? "warning" : "success";
    const box = notice(tone, title, `${body}${words ? ` ${words}` : ""}`, null, { id: "sa-summary", tabindex: -1 });
    results.replaceChildren(box, ...SA_OUTCOMES.filter(([k]) => by[k].length).map(([k, label, about]) => el("section", { class: "stack-2", "aria-labelledby": `sa-h-${k}` },
      el("h3", { id: `sa-h-${k}`, text: `${label} (${saNum(by[k].length)})` }), about ? el("p", { class: "small muted", text: about }) : null,
      el("ul", { class: "rows" }, by[k].map((r) => el("li", { class: "row row--no-lead" }, el("div", {},
        el("div", { class: "row__title", text: r.title }), el("div", { class: "row__meta", text: [FIND_TYPE[r.tab], r.said].filter(Boolean).join(" · ") }))))))));
    bar.hidden = true; waiting.hidden = true; slow.hidden = true; counts.hidden = true;
    note.textContent = "Closing this window clears the results. They are not kept.";
    const close = el("button", { type: "button", class: "btn btn--primary", "data-closes": true }, "Close");
    panel.setFoot([close]);
    say(`${title}. ${body}${words ? ` ${words}` : ""}`);
    live.classList.add("visually-hidden");  // the notice says the same in the window
    box.removeAttribute("role");  // one announcement: the live region's
    box.focus();
    return true;
  };
  const tick = async () => {
    if (document.hidden || ended) return;  // a hidden tab waits
    try { const r = await api("/api/find-wanted?watch=1"); draw(r.run || {}); } catch { /* try again at the next tick */ }
  };
  if (!draw(first)) timer = setInterval(tick, 5000);
  return panel;
}
