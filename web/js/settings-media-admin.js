// Settings, Apps, the media server tab, Administration (DASH-568): the media server's own admin jobs, done from Starboard so a
// person need not open its own dashboard. Each part is read from the server only when a person asks (nothing runs at rest), and
// the last part says, for every job, where it is done: Starboard, the server's own page (with a link), or nobody can through the
// server's interface. Plain lists and buttons from the design system; a change asks first when it is large and is written to the audit log.

const WHO = { starboard: ["In Starboard", "success", "circle-check"], later: ["Not in Starboard yet", "warning", "clock"],
  server: ["In the server's own page", "info", "external-link"], no: ["Not possible", "muted", "minus"] };

async function startMediaAdmin() {
  const root = $("#media-admin-sections");
  if (!root) return;
  let ov;
  try { ov = await api("/api/media-server/admin"); } catch (e) { root.replaceChildren(notice("danger", "Could not load Administration", e.message)); return; }
  root.removeAttribute("aria-busy");
  if (!ov.active) { root.replaceChildren(); return; }
  const said = el("div", { class: "stack-2", role: "status", "aria-live": "polite", id: "ma-said", tabindex: "-1" });
  const say = (tone, title, text) => said.replaceChildren(notice(tone, title, text));
  const part = (id, title, text, ...content) => el("div", { class: "stack-2", "data-part": id },
    el("h3", { id: `${id}-h`, text: title }), text ? el("p", { class: "small muted", text }) : null, ...content);
  const holder = () => el("div", { class: "stack-2", "aria-live": "polite" });
  const readButton = (label, box, draw) => {
    const b = el("button", { type: "button", class: "btn" }, icon("refresh-cw"), label);
    b.addEventListener("click", async () => {
      b.disabled = true;
      box.replaceChildren(el("p", { class: "muted", text: `Asking ${ov.name}…` }));
      try { await draw(box); } catch (err) { box.replaceChildren(notice("warning", `${ov.name} did not answer`, err.message)); }
      finally { b.disabled = false; b.focus(); }
    });
    return b;
  };
  const table = (caption, columns, rows) => el("div", { class: "table-wrap", "data-stack": true }, el("table", { class: "table table--middle" },
    el("caption", { class: "visually-hidden", text: caption }),
    el("thead", {}, el("tr", {}, columns.map((text) => el("th", { scope: "col", text })))), el("tbody", {}, rows)));
  const parts = [];

  // Now playing, People, Libraries, Scheduled tasks, Backups, Devices and API keys: the shared pages (DASH-857), filled by
  // the media server's adapter, so they look and behave the same for every app that has them.
  try { parts.push(...await sharedParts(ov.active, say)); } catch (err) { parts.push(notice("warning", "Some parts did not load", err.message)); }
  if (ov.parts.includes("activity")) {
    const box = holder();
    const draw = async (into) => {
      const { rows } = await api("/api/media-server/admin/activity");
      into.replaceChildren(rows.length ? table(`Recent activity in ${ov.name}`, ["When", "What", "Who"],
        rows.map((r) => el("tr", {}, el("td", { text: r.when }), el("td", { text: r.what }), el("td", { text: r.who })))) : emptyState("Nothing yet", `${ov.name} has no activity to show.`));
    };
    parts.push(part("ma-activity", "Activity", "The most recent things the server records: sign-ins, plays and changes.",
      el("div", { class: "actions" }, readButton("Read the activity", box, draw)), box));
  }
  if (ov.parts.includes("logs")) {
    const box = holder();
    const draw = async (into) => {
      const { rows } = await api("/api/media-server/admin/logs");
      const view = el("div", { class: "stack-2", "aria-live": "polite" });
      into.replaceChildren(rows.length ? el("ul", { class: "rows" }, rows.map((r) => {
        const open = el("button", { type: "button", class: "btn" }, icon("file-text"), "Show the end", el("span", { class: "visually-hidden", text: ` of ${r.name}` }));
        open.addEventListener("click", async () => {
          open.disabled = true;
          try {
            const { text } = await api(`/api/media-server/admin/log?name=${encodeURIComponent(r.name)}`);
            view.replaceChildren(el("h4", { text: r.name }), el("pre", { class: "code-block", tabindex: "0", "aria-label": `The last lines of ${r.name}`, text }));
          } catch (err) { view.replaceChildren(notice("warning", "The log did not open", err.message)); }
          finally { open.disabled = false; open.focus(); }
        });
        return el("li", { class: "row" }, el("div", { class: "row__main" }, el("strong", { class: "row__title", text: r.name }),
          el("span", { class: "small muted", text: [r.when, formatBytes(r.size)].filter(Boolean).join(" · ") })), el("div", { class: "row__side" }, open));
      })) : emptyState("No log files", `${ov.name} lists no log files.`), view);
    };
    parts.push(part("ma-logs", "Logs", "The server's own log files. Starboard shows the last 300 lines of one.",
      el("div", { class: "actions" }, readButton("Read the log files", box, draw)), box));
  }

  // A few settings, each applied at once with a saved note beside it (the design system's pattern): video conversion, network, name.
  const settingsPart = (id, part, title, text, readLabel) => {
    const box = holder();
    const draw = async (into) => {
      const { rows } = await api(`/api/media-server/admin/${part}`);
      const list = el("ul", { class: "settings-list", "aria-label": title });
      const apply = async (row, value, undo, slot) => {
        try {
          if (row.confirm && !(await confirmDialog({ title: "Change this setting?", confirm: "Change it", danger: true,
            message: `${row.label}: this can cut people off from ${ov.name}. You can change it back here.` }))) { undo(); return; }
          const r = await api("/api/media-server/admin/setting", { method: "POST", body: { part, key: row.key, value, confirm: !!row.confirm } });
          SharedComponents.savedNote(slot, r.said); announce(r.said);
        } catch (err) { undo(); say("danger", "That did not work", err.message); }
      };
      rows.forEach((r, i) => {
        const labelId = `${id}-l${i}`, slot = SharedComponents.savedSlot(`${id}-saved${i}`);
        let control;
        if (r.kind === "switch") {
          const box = el("input", { type: "checkbox", role: "switch", "aria-labelledby": labelId, checked: r.value === true });
          box.addEventListener("change", () => apply(r, box.checked, () => { box.checked = !box.checked; }, slot));
          control = el("label", { class: "switch" }, box);
        } else if (r.kind === "choice") {
          control = el("select", { class: "select", "aria-labelledby": labelId }, r.choices.map(([v, w]) => el("option", { value: v, text: w, selected: v === r.value })));
          let last = r.value;
          control.addEventListener("change", () => apply(r, control.value, () => { control.value = last; }, slot).then?.(() => { last = control.value; }));
        } else if (r.kind === "text") {
          control = el("input", { type: "text", class: "input", "aria-labelledby": labelId, value: r.value, maxlength: "300" });
          const save = el("button", { type: "button", class: "btn" }, "Save", el("span", { class: "visually-hidden", text: ` ${r.label}` }));
          save.addEventListener("click", async () => { save.disabled = true; await apply(r, control.value, () => {}, slot); save.disabled = false; save.focus(); });
          control = el("div", { class: "actions" }, control, save);
        } else control = el("span", { text: r.value });
        list.append(settingRow(r.label, r.hint, el("div", { class: "actions" }, control, slot), labelId));
      });
      into.replaceChildren(list);
    };
    return part2(id, title, text, readButton(readLabel, box, draw), box);
  };
  const part2 = (id, title, text, button, box) => part(id, title, text, el("div", { class: "actions" }, button), box);


  if (ov.parts.includes("playback")) parts.push(settingsPart("ma-playback", "playback", "Video conversion",
    "How the server converts video for a screen that cannot play it as it is. Each choice applies at once. The test of which kind works is in System, Overview.", "Read the video conversion settings"));
  if (ov.parts.includes("network")) parts.push(settingsPart("ma-network", "network", "Network and remote access",
    "Turn remote access and UPnP on or off here. Each asks first. The page shows the ports and HTTPS, and you change them in the server's own page.", "Read the network settings"));
  if (ov.parts.includes("branding")) parts.push(settingsPart("ma-branding", "branding", "Server name and sign-in message",
    "The name shown when people choose a server, and a message on the sign-in page. Save applies it at once.", "Read the name and message"));
  // Where each job is done: nothing is hidden, and a job Starboard cannot do says why.
  const base = typeof jellyfinBase === "function" ? jellyfinBase(ov.address) : "";
  const where = (c) => {
    if (!c.page) return null;
    const href = c.page.startsWith("/") ? (base ? base + c.page : "") : c.page;
    return href ? newTabLink(href, `Open ${ov.name}'s page`, { about: ov.name }) : null;
  };
  parts.push(part("ma-coverage", "Where each job is done", `Every administration job ${ov.name} has, and where to do it. Starboard does what ${ov.name}'s own interface allows; the rest is marked, with the reason.`,
    table(`Where each ${ov.name} administration job is done`, ["Job", "Where", "What to do"], ov.coverage.map((c) => {
      const [words, tone, ic] = WHO[c.who] || WHO.no;
      return el("tr", {}, el("th", { scope: "row", text: c.job }), el("td", {}, chip(words, tone, ic)), el("td", {}, el("span", { text: c.says }), where(c) ? el("div", {}, where(c)) : null));
    }))));

  root.replaceChildren(section("ms-admin", "Administration", `Run ${ov.name} from Starboard. Each part reads ${ov.name} only when you ask.`, versionRow(ov.active), said, ...parts));
}
