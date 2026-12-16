// Add the books a series is missing (DASH-788). On the Series page of Books and Audiobooks: one button for every series;
// on an opened series: one for that series. Reelix finds the books (GET /bookseries/missing); this shows them for a choice,
// follows the ones chosen and says what happens next. Nothing is searched. A run goes on in the server when the page is left,
// and the page says how it is going when it is opened again.
(() => {
  const path = location.pathname;
  const params = new URLSearchParams(location.search);
  const groups = document.querySelector("[data-library-groups]");
  const tab = groups ? groups.dataset.libraryGroups
    : /library-audiobooks\.html$/.test(path) ? "audiobooks" : /library-books\.html$/.test(path) ? "books" : "";
  if (tab !== "books" && tab !== "audiobooks") return;
  const by = groups ? groups.dataset.by || "" : params.get("by") || "";
  const group = groups ? "" : params.get("group") || "";
  if (by || (!groups && !group)) return;  // authors and narrators are not series; the wall without a series open has no place for it
  const kind = tab === "books" ? ["ebook", "ebooks"] : ["audiobook", "audiobooks"];
  const base = `/api/library/series-missing?tab=${tab}`;
  const noun = (n, f = kind[0]) => `${n.toLocaleString("en-GB")} ${n === 1 ? f : `${f}s`}`;

  // The words about a run, in one polite status under the heading (a live region, found again when the page is opened).
  let status = null;
  function say(node, { focus = false } = {}) {
    if (!status) {
      status = el("div", { id: "series-missing-status", role: "status", tabindex: "-1" });
      (document.querySelector(".page-head") || document.querySelector("main")).after(status);
    }
    status.replaceChildren(node);
    if (focus) status.focus();
  }

  async function follow(button) {
    await api(base, { method: "POST", body: { ids: button.chosen, group } });
    return watch(button);
  }

  // Asks for progress every 1.5 seconds while a run works; one small request each time.
  async function watch(button) {
    for (;;) {
      let p;
      try { p = await api(`/api/library/series-missing/progress?tab=${tab}`); }
      catch (e) { say(notice("warning", "Could not check how it is going", `${e.message}. The books are still being added; open this page again to check.`)); return; }
      if (p.state !== "working" && p.format !== kind[0]) return;  // a finished run of the other format is not this tab's news
      if (p.state === "working") {
        const what = { following: "Following", adding: "Adding", searching: "Searching for" }[p.phase] || "Adding";
        const line = p.phase === "searching" ? `${what} ${p.searched.toLocaleString("en-GB")} of ${p.searching.toLocaleString("en-GB")} that are out, 10 at a time, a minute apart.`
          : `${what} ${noun(p.total, p.format)}: ${p.done.toLocaleString("en-GB")} done.`;
        say(el("div", { class: "notice" }, icon("loader"), el("div", {}, el("p", { text: line }),
          el("div", { class: "progress progress--busy" }, el("span")))));
        await new Promise((r) => setTimeout(r, 1500));
        await visible();
        continue;
      }
      if (p.state === "done") {
        const bits = [p.searched ? `Reelix is searching for ${p.searched.toLocaleString("en-GB")} that are out.` : "",
          p.not_out ? `${noun(p.not_out, p.format)} ${p.not_out === 1 ? "is" : "are"} not out yet. Reelix follows ${p.not_out === 1 ? "it" : "them"} and searches when a release appears.` : "",
          p.unsearched ? `${p.unsearched.toLocaleString("en-GB")} more are in Wanted and not searched yet: a run searches 100 at most. Search from Wanted for the rest.` : "",
          p.skipped ? `${p.skipped.toLocaleString("en-GB")} no longer missing, left alone.` : "",
          p.failed?.length ? `Could not find ${p.failed.length.toLocaleString("en-GB")}: ${p.failed.slice(0, 5).join(", ")}${p.failed.length > 5 ? " and more" : ""}.` : ""].filter(Boolean);
        const idle = document.activeElement === document.body || document.activeElement === button;
        say(notice("success", `${noun(p.done, p.format)} added to Wanted`, bits.join(" "),
          el("a", { class: "btn", href: `/wanted-${tab}.html` }, "Open Wanted")), { focus: idle });
      } else if (p.state === "failed") {
        say(notice("danger", "Adding books stopped", `${p.error || "Reelix did not answer"}. Books already added stay in Wanted. Try again to add the rest.`), { focus: true });
      }
      return;
    }
  }

  // The choice: every book ticked, in its series, with what is left out and what happens next.
  function choice(found) {
    const boxes = [];
    const count = el("p", { class: "small", role: "status", id: "series-missing-count" });
    const update = () => {
      const n = new Set(boxes.filter((b) => b.checked).map((b) => b.value)).size;
      count.textContent = `${n.toLocaleString("en-GB")} of ${found.books.toLocaleString("en-GB")} chosen`;
    };
    const lists = found.series.map((s) => el("fieldset", { class: "stack-2" },
      el("legend", { class: "field__label", text: s.title }),
      el("div", {}, s.books.map((b) => {
        const box = el("input", { type: "checkbox", value: String(b.id), checked: true });
        boxes.push(box);
        box.addEventListener("change", update);
        const words = [b.position ? `Book ${b.position}` : "", b.title, b.author ? `by ${b.author}` : ""].filter(Boolean).join(": ").replace(": by", " by")
          + (b.not_out ? ` (Not out yet${b.date ? `, ${b.date}` : ""})` : "") + (b.source === "audible" ? " (from Audible)" : " (from Reelix)");
        return el("label", { class: "check" }, box, el("span", { class: "check__text", text: words }));
      }))));
    update();
    const left = found.left_out.length
      ? el("div", {}, el("p", { text: "Left out:" }), el("ul", {}, found.left_out.map((l) => el("li", { text: `${l.count.toLocaleString("en-GB")} ${l.text}` }))))
      : null;
    const message = [
      el("p", { text: `Reelix will follow or add ${noun(found.books)} from ${found.series.length.toLocaleString("en-GB")} series. They join Wanted.` }),
      el("p", { text: "Books that are out are searched for in groups of 10, a minute apart, up to 100 a run. Books not out yet are followed, and Reelix searches when a release appears." }),
      found.from_audible ? el("p", { text: `${found.from_audible.toLocaleString("en-GB")} come from Audible: Reelix does not know them yet, so each is searched for in the book catalogue and added.` }) : null,
      count, left, ...lists];
    return { message, boxes };
  }

  async function open(button) {
    if (button.getAttribute("aria-disabled") === "true") return;
    button.setAttribute("aria-disabled", "true");
    say(el("p", { text: "Checking which books are missing." }));
    let found;
    try { found = await api(group ? `${base}&group=${encodeURIComponent(group)}` : base); }
    catch (e) { button.removeAttribute("aria-disabled"); say(notice("danger", "Could not check for missing books", e.message)); return; }
    button.removeAttribute("aria-disabled");
    if (!found.supported) {
      say(notice("warning", "This Reelix cannot list missing books yet", "Update Reelix, then try again. Nothing was changed."), { focus: true });
      return;
    }
    if (!found.books) {
      const why = found.left_out.map((l) => `${l.count.toLocaleString("en-GB")} ${l.text}`).join(", ");
      say(notice("info", group ? "No missing books in this series" : "No missing books in any series",
        `Reelix knows no other ${kind[1]} in ${group ? "this series" : "your series"} that you do not follow.${why ? ` Left out: ${why}.` : ""}`), { focus: true });
      return;
    }
    status?.replaceChildren();
    const { message, boxes } = choice(found);
    const yes = await confirmDialog({ title: `Add ${noun(found.books)} to Wanted?`, message, confirm: "Add to Wanted", careful: true });
    if (!yes) { button.focus(); return; }
    button.chosen = [...new Set(boxes.filter((b) => b.checked).map((b) => b.value))];
    if (!button.chosen.length) { say(notice("info", "Nothing was added", "No books were chosen."), { focus: true }); return; }
    say(el("p", { text: "Starting." }));
    try { await follow(button); }
    catch (e) { say(notice("danger", "Could not add the books", e.message), { focus: true }); }
  }

  const button = el("button", { type: "button", class: "btn", id: "series-missing-button" }, icon("plus"),
    group ? "Add missing books in this series" : "Add missing books in every series");
  button.addEventListener("click", () => open(button));
  if (groups) document.querySelector(".toolbar__end")?.prepend(button);
  else if (document.querySelector("#lib-actions")) document.querySelector("#lib-actions").prepend(button);  // with Bring in media and Select several
  else document.querySelector(".page-head")?.append(el("div", { class: "actions" }, button));

  // A run that is going on, or finished a moment ago, is said again when the page is opened.
  api(`/api/library/series-missing/progress?tab=${tab}`).then((p) => { if (p.state !== "idle") watch(button); }).catch(() => {});
})();
