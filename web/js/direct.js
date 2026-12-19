// Downloads, From a link (DASH-217): paste a YouTube or Spotify link, see what it holds, choose sound or video, and
// follow the queue with Cancel and Try again. Reelix's full version does the downloading; it keeps this behind its
// admin password, so Starboard asks for it (rxCall in reelix-settings.js).
// A torrent file or a newsgroup file (DASH-677): chosen or dropped, checked by Starboard and sent to the download app
// that is installed for it. This part works with either edition of Reelix.

function fileSection(status) {
  const torrent = status.torrent?.app, nzb = status.nzb?.app;
  const file = el("input", { type: "file", id: "dl-file", accept: ".torrent,.nzb,application/x-bittorrent,application/x-nzb" });
  const send = el("button", { type: "submit", class: "btn btn--primary" }, icon("upload"), "Send to the download app");
  // One general category, the same set as Recently finished and the Queue. Starboard works out the download category your apps
  // use for it (read from Sonarr, Radarr, Lidarr, Readarr and Reelix); Other, or none set up, sends the file without one.
  const general = status.categories || [{ id: "film", name: "Films" }, { id: "series", name: "Series" }, { id: "music", name: "Music" }, { id: "book", name: "Books" }, { id: "audiobook", name: "Audiobooks" }, { id: "radio", name: "Radio series" }, { id: "other", name: "Other" }];
  const category = el("select", { class: "select", id: "dl-category" }, general.map((c) => el("option", { value: c.id, text: c.name })));
  const categoryHint = el("p", { class: "small muted", id: "dl-category-hint", "aria-live": "polite" });
  category.setAttribute("aria-describedby", "dl-category-hint");
  const kindOf = () => (/\.nzb$/i.test(file.files[0]?.name || "") ? "nzb" : "torrent");
  const sayCategory = () => {
    const k = kindOf(), map = status[k]?.map || {}, id = category.value, label = (general.find((c) => c.id === id)?.name || "").toLowerCase();
    const name = map[id] || (id === "audiobook" ? map.book : ""), same = id === "audiobook" && !map.audiobook && map.book;
    const more = id === "book" ? " Audiobooks have their own choice." : "";
    categoryHint.textContent = !status[k]?.app ? ""
      : id === "other" ? "Starboard sends the file without a category."
      : same ? `Your apps have no separate category for audiobooks, so Starboard sends the file with the books category ${name}.`
      : name ? `Starboard sends the file with the category ${name}, which your apps use for ${label}.${more}`
      : `Your apps have no category for ${label}, so Starboard sends the file without one. An app may not import it.${more}`;
  };
  const chooseFirst = (k) => {  // when your apps use categories for only one kind, that kind is chosen
    const set = Object.keys(status[k]?.map || {});
    category.value = set.length === 1 ? set[0] : "other";
    sayCategory();
  };
  category.addEventListener("change", sayCategory);
  const said = el("p", { id: "dl-file-said", class: "small", role: "status" });
  const hint = `A .torrent file goes to ${torrent || "qBittorrent"} and an .nzb file goes to ${nzb || "NZBGet or SABnzbd"}. `
    + `Up to ${status.torrent?.max_mb || 5} MB for a torrent file and ${status.nzb?.max_mb || 25} MB for a newsgroup file. Starboard checks the file and does not keep it.`;
  const add = (what, app) => notice("info", `No download app for ${what}`, `Add ${app} to send ${what === "torrent files" ? ".torrent" : ".nzb"} files from here.`,
    el("a", { class: "btn", href: "/install-apps.html" }, "Add a download app"));
  const form = el("form", { class: "form-stack drop-target", novalidate: true },
    field("Torrent file or newsgroup file", filePicker(file, { choose: "Choose a file" }), { hint }),
    el("div", { class: "field" }, el("label", { for: "dl-category", text: "Category" }), category, categoryHint),
    el("p", { class: "small muted", text: "You can also drop a file on this section." }),
    el("div", { class: "actions" }, send), said);
  chooseFirst("torrent");
  file.addEventListener("change", () => chooseFirst(kindOf()));
  const over = (on) => form.classList.toggle("is-dropping", on);
  for (const name of ["dragenter", "dragover"]) form.addEventListener(name, (e) => { if ([...(e.dataTransfer?.types || [])].includes("Files")) { e.preventDefault(); over(true); } });
  form.addEventListener("dragleave", (e) => { if (!form.contains(e.relatedTarget)) over(false); });
  form.addEventListener("drop", (e) => {
    e.preventDefault();
    over(false);
    const dropped = e.dataTransfer?.files;
    if (!dropped?.length) return;
    file.files = dropped;
    file.dispatchEvent(new Event("change"));
    said.textContent = `${dropped[0].name} chosen. Select Send to the download app to send it.`;
  });
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    setError(file, "");
    said.textContent = "";
    const chosen = file.files[0];
    if (!chosen) { setError(file, "Choose a .torrent or .nzb file"); file.focus(); return; }
    if (!/\.(torrent|nzb)$/i.test(chosen.name)) { setError(file, "Choose a torrent file (.torrent) or a newsgroup file (.nzb)"); file.focus(); return; }
    send.disabled = true;
    try {
      const res = await fetch(`/api/downloads/file?${new URLSearchParams({ name: chosen.name, category: category.value })}`, { method: "POST", credentials: "same-origin",
        headers: { "X-Starboard": "1", Accept: "application/json", "Content-Type": "application/octet-stream" }, body: chosen });
      let out = {};
      try { out = await res.json(); } catch { /* empty */ }
      if (!res.ok) throw new Error(out.error || `Something went wrong (error ${res.status})`);
      said.textContent = `${out.said}.`;
      form.reset();
      chooseFirst("torrent");
    } catch (err) { setError(file, err.message); file.focus(); }
    finally { send.disabled = false; if (!document.activeElement || document.activeElement === document.body) send.focus(); }
  });
  return section("dl-file", "A torrent file or a newsgroup file", "Choose or drop a .torrent or .nzb file. Starboard sends it to the download app on your server. Download only what you have the right to.",
    ...[!torrent && add("torrent files", "qBittorrent"), !nzb && add("newsgroup files", "NZBGet or SABnzbd")].filter(Boolean), form);
}

// settings-core.js starts the page (header, menus, sign-in); this only fills it.
document.addEventListener("DOMContentLoaded", async () => {
  const root = $("#direct");
  let about = {};
  try { about = await api("/api/reelix/admin/about"); } catch { /* said below */ }
  let fileStatus = {};
  try { fileStatus = await api("/api/downloads/file"); } catch { /* the section still draws, with the usual names */ }
  const files = fileSection(fileStatus);
  root.removeAttribute("aria-busy");
  if (about.edition !== "full") {
    root.replaceChildren(notice("info", "Links need the full version of Reelix", "Switch to it in Settings, Your install, to download from a YouTube or Spotify link. A torrent file or a newsgroup file works as it is."), files);
    return;
  }
  rxAbout = about;
  const link = el("input", { class: "input", id: "direct-link", type: "url", placeholder: "https://", autocomplete: "off", spellcheck: "false" });
  const mode = el("select", { class: "select", id: "direct-mode" }, [["audio", "Sound only (music, podcasts)"], ["video", "Video"]].map(([v, t]) => el("option", { value: v, text: t })));
  const seen = el("div", { "aria-live": "polite" });
  const look = el("button", { type: "button", class: "btn" }, "Show what it holds");
  const get = el("button", { type: "button", class: "btn btn--primary" }, icon("download"), "Download");
  // The queue is the rows with columns (DASH-802, like the download queue's DASH-793): link, bar, done, state and the buttons.
  const list = el("div", { class: "rows" });
  const body = () => ({ url: link.value.trim(), mode: mode.value, playlist: true });
  const showQueue = (r) => {
    if (!r.items.length) { list.className = "rows"; list.removeAttribute("role"); list.removeAttribute("aria-labelledby"); list.replaceChildren(el("div", { class: "empty", text: "Nothing downloaded from a link yet." })); return; }
    list.className = "rows rows--grid";
    list.setAttribute("role", "table");
    list.setAttribute("aria-labelledby", "dl-queue-h");
    const heads = [["name", "Link"], ["bar", "Progress"], ["done", "Done"], ["state", "State"]];
    const head = el("div", { class: "rows__head", role: "row" }, heads.map(([col, h]) => el("span", { class: `row__${col}`, role: "columnheader", text: h })));
    list.replaceChildren(head, ...r.items.map((d) => {
      const act = (what, label) => { const b = el("button", { type: "button", class: "btn btn--quiet btn--compact" }, label);
        b.addEventListener("click", async () => { try { const o = await rxCall("direct", "change", { id: d.id, what }, "change a download"); if (o) showQueue(o); } catch (e) { problem(e.message, b); } }); return b; };
      const pct = Math.round((d.progress || 0) * 100);
      const bar = SharedComponents.progress({ label: `${d.url}, ${pct}% downloaded`, value: pct, max: 100 });
      SharedComponents.setProgress(bar, pct, `${pct}% downloaded`);
      const label = d.state ? d.state.charAt(0).toUpperCase() + d.state.slice(1) : "";
      const tone = d.state === "failed" ? "danger" : d.state === "done" ? "success" : "info";
      const buttons = ["queued", "running", "downloading"].includes(d.state) ? act("cancel", "Cancel") : d.state === "failed" ? act("retry", "Try again") : null;
      return el("div", { class: "row row--grid", role: "row" },
        el("div", { class: "row__name", role: "cell" }, el("div", { class: "row__title", text: d.url }),
          el("div", { class: "row__meta", text: [d.source === "spotify" ? "Spotify" : "YouTube", d.message].filter(Boolean).join(" · ") })),
        el("div", { class: "row__bar", role: "cell" }, bar),
        el("div", { class: "row__done numeric", role: "cell", text: `${pct}%` }),
        el("div", { class: "row__state", role: "cell" }, chip(label, tone), buttons ? el("div", { class: "actions" }, buttons) : null));
    }));
  };
  look.addEventListener("click", async () => {
    setError(link, "");
    try { const r = await rxCall("direct", "preview", body(), "read the link"); if (r) seen.replaceChildren(el("p", {}, el("strong", { text: r.title || "Found" })),
      el("ul", {}, r.items.slice(0, 20).map((t) => el("li", { text: t }))), r.more ? el("p", { class: "small muted", text: "And more." }) : null); }
    catch (e) { setError(link, e.message); link.focus(); }
  });
  get.addEventListener("click", async () => {
    setError(link, "");
    try { const r = await rxCall("direct", "start", body(), "download from the link"); if (r) { showQueue(r); toast(r.done); link.value = ""; seen.replaceChildren(); } }
    catch (e) { setError(link, e.message); link.focus(); }
  });
  const open = el("button", { type: "button", class: "btn" }, icon("lock"), "Show the downloads");
  open.addEventListener("click", async () => { try { const r = await rxCall("direct", "queue", {}, "show the downloads"); if (r) { showQueue(r); open.hidden = true; } } catch (e) { problem(e.message, open); } });
  root.replaceChildren(
    section("dl-link", "Paste a link", "A video, a playlist, a song or an album. Download only what you have the right to.",
      el("div", { class: "form-stack" }, field("Link", link, { hint: "From youtube.com, youtu.be or open.spotify.com." }), field("What to keep", mode)),
      el("div", { class: "actions" }, get, look), seen),
    files,
    section("dl-queue", "Downloads from links", "Newest first. Finished music goes into the folder set in Settings, Reelix.", list, el("div", { class: "actions" }, open)));
});
