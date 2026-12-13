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
  const ask = async (path, body) => {
    try { const r = await api(path, { method: "POST", body }); announce(r.said); say("success", "Asked", r.said); return true; }
    catch (err) { say("danger", "That did not work", err.message); return false; }
  };
  const parts = [];

  if (ov.parts.includes("libraries")) {
    const box = holder();
    const draw = async (into) => {
      const { rows } = await api("/api/media-server/admin/libraries");
      const all = el("button", { type: "button", class: "btn" }, icon("scan-search"), "Scan every library");
      all.addEventListener("click", async () => { all.disabled = true; await ask("/api/media-server/admin/scan", { id: "", how: "new" }); all.disabled = false; all.focus(); });
      into.replaceChildren(rows.length ? el("ul", { class: "rows" }, rows.map((r) => {
        const scan = el("button", { type: "button", class: "btn" }, icon("scan-search"), "Scan", el("span", { class: "visually-hidden", text: ` ${r.name} for new and changed files` }));
        scan.addEventListener("click", async () => { scan.disabled = true; await ask("/api/media-server/admin/scan", { id: r.id, how: "new" }); scan.disabled = false; scan.focus(); });
        const full = el("button", { type: "button", class: "btn" }, icon("refresh-cw"), "Refresh everything", el("span", { class: "visually-hidden", text: ` in ${r.name}` }));
        full.addEventListener("click", async () => {
          if (!(await confirmDialog({ title: `Refresh everything in ${r.name}?`, confirm: "Refresh everything",
            message: `${ov.name} reads every file and every picture and detail again. This can take a long time and uses the server's processor.` }))) { full.focus(); return; }
          full.disabled = true; await ask("/api/media-server/admin/scan", { id: r.id, how: "all" }); full.disabled = false; full.focus();
        });
        return el("li", { class: "row" }, el("div", { class: "row__main" }, el("strong", { class: "row__title", text: r.name }),
          el("span", { class: "small muted", text: [r.type, r.count != null ? `${r.count.toLocaleString("en-GB")} items` : "", r.folders.join(", ")].filter(Boolean).join(" · ") })),
        el("div", { class: "row__side" }, el("div", { class: "actions" }, scan, full)));
      })) : emptyState("No libraries yet", `${ov.name} has no libraries. Add one in its own page: the list at the end says where.`), el("div", { class: "actions" }, all));
    };
    parts.push(part("ma-libraries", "Libraries", "Each library with its folders. Scan checks for new and changed files. Refresh everything reads every file again.",
      el("div", { class: "actions" }, readButton("Read the libraries", box, draw)), box));
  }
  if (ov.parts.includes("tasks")) {
    const box = holder();
    const draw = async (into) => {
      const { rows } = await api("/api/media-server/admin/tasks");
      into.replaceChildren(el("ul", { class: "rows" }, rows.map((t) => {
        const run = el("button", { type: "button", class: "btn", disabled: t.state === "running" }, icon("play"), "Run now", el("span", { class: "visually-hidden", text: ` ${t.name}` }));
        run.addEventListener("click", async () => { run.disabled = true; await ask("/api/media-server/admin/run", { id: t.id }); run.disabled = false; run.focus(); });
        return el("li", { class: "row" }, el("div", { class: "row__main" }, el("strong", { class: "row__title", text: t.name }),
          el("div", {}, chip(t.state === "running" ? "Running now" : "Not running", t.state === "running" ? "info" : "muted", t.state === "running" ? "loader" : "circle")),
          el("span", { class: "small muted", text: [t.group, `Runs ${t.when}`, t.last ? `Last: ${t.last}` : ""].filter(Boolean).join(" · ") })),
        el("div", { class: "row__side" }, run));
      })));
    };
    parts.push(part("ma-tasks", "Scheduled tasks", "What the server does by itself, and when. Run now starts one at once. Starboard shows when each runs; to change the times, use the server's own page.",
      el("div", { class: "actions" }, readButton("Read the scheduled tasks", box, draw)), box));
  }
  if (ov.parts.includes("users")) {
    // People (#299): search, tick one or more, then one action in the selection bar. A change that could lock you out is refused by
    // Starboard before anything is sent; Remove asks first in a danger dialog; each change is written to the audit log, never a key.
    const box = holder();
    const draw = async (into) => {
      const { rows: people } = await api("/api/media-server/admin/users");
      const chosen = new Set();
      let query = "";
      const find = el("input", { type: "search", id: "ma-users-find", class: "input", autocomplete: "off" });
      const count = el("p", { class: "small muted", role: "status", "aria-live": "polite", id: "ma-users-count" });
      const list = el("div", { class: "stack-2" });
      const barText = el("span", { class: "selection-bar__text", "aria-live": "polite", text: "0 selected" });
      const verbs = [["pause", "Pause", "pause"], ["resume", "Resume", "play"], ["admin", "Make administrator", "shield-check"], ["not_admin", "End administrator", "shield-off"]];
      const run = async (what, btn) => {
        const ids = [...chosen];
        if (what === "remove" && !(await confirmDialog({ title: `Remove ${ids.length === 1 ? "this person" : `these ${ids.length} people`} from ${ov.name}?`, confirm: "Remove", danger: true,
          message: `${ov.name} deletes the account and what it has watched. This cannot be undone. The person's films and series are not touched.` }))) { btn.focus(); return; }
        btn.disabled = true;
        try {
          const r = await api("/api/media-server/admin/users", { method: "POST", body: { ids, what, confirm: what === "remove" } });
          announce(r.said); say("success", "Done", r.said + (r.skipped.length ? `: ${r.skipped.map((x) => `${x.name || "one person"} (${x.why.toLowerCase()})`).join(", ")}` : ""));
          await draw(into); $("#ma-users-find")?.focus();
        } catch (err) { say("danger", "That did not work", err.message); btn.disabled = false; btn.focus(); }
      };
      const bar = el("div", { class: "selection-bar", role: "region", "aria-label": `Chosen people in ${ov.name}`, hidden: true }, barText,
        ...verbs.map(([what, label, ic]) => { const b = el("button", { type: "button", class: "btn" }, icon(ic), label); b.addEventListener("click", () => run(what, b)); return b; }),
        (() => { const b = el("button", { type: "button", class: "btn btn--danger" }, icon("trash-2"), "Remove"); b.addEventListener("click", () => run("remove", b)); return b; })(),
        (() => { const b = el("button", { type: "button", class: "btn btn--quiet" }, "Clear"); b.addEventListener("click", () => { chosen.clear(); paint(); find.focus(); }); return b; })());
      const paint = () => {
        const q = query.trim().toLowerCase();
        const shown = people.filter((p) => !q || p.name.toLowerCase().includes(q));
        const all = el("input", { type: "checkbox", id: "ma-users-all", "aria-label": "Choose everyone shown", checked: shown.length > 0 && shown.every((p) => chosen.has(p.id)) });
        all.indeterminate = shown.some((p) => chosen.has(p.id)) && !all.checked;
        all.addEventListener("change", () => { shown.forEach((p) => (all.checked ? chosen.add(p.id) : chosen.delete(p.id))); paint(); $("#ma-users-all")?.focus(); });
        count.textContent = q ? `${shown.length} of ${people.length} people` : `${people.length} ${people.length === 1 ? "person" : "people"}`;
        list.replaceChildren(shown.length ? el("div", { class: "stack-2" }, el("label", { class: "check" }, all, el("span", { text: "Choose everyone shown" })),
          dataListTable({ caption: `People in ${ov.name}`, nameLabel: "Name", single: true,
            columns: [{ key: "rights", label: "Rights", col: "col-state" }, { key: "state", label: "State", col: "col-state" }],
            rows: shown.map((p) => {
              const tick = el("input", { type: "checkbox", class: "updates-choose", "aria-label": `Choose ${p.name}`, checked: chosen.has(p.id) });
              tick.addEventListener("change", () => { if (tick.checked) chosen.add(p.id); else chosen.delete(p.id); paint(); document.querySelector(`[data-key="${CSS.escape(p.id)}"] input`)?.focus(); });
              return { key: p.id, selected: chosen.has(p.id), name: listName({ tick: el("label", { class: "list-name__pick" }, tick), name: p.name, sub: `Last active: ${p.seen ? formatDate(p.seen) : "never"}` }),
                cells: { rights: p.admin ? "Administrator" : "Person",
                  state: listStatus(p.paused ? chip("Paused", "warning", "pause") : chip("Active", "success", "circle-check"), p.hidden ? chip("Hidden", "muted", "eye-off") : null) } };
            }) })) : emptyState("Nobody found", q ? "No one has that name. Clear the search to show everyone." : `${ov.name} has no accounts.`));
        barText.textContent = `${chosen.size} selected`;
        bar.hidden = !chosen.size;
      };
      find.addEventListener("input", () => { query = find.value; paint(); });
      into.replaceChildren(el("div", { class: "stack-2" }, el("label", { for: "ma-users-find", class: "label", text: "Search people" }), find, count, list, bar));
      paint();
    };
    parts.push(part("ma-users", "People", `Pause or resume an account, make or end an administrator, or remove an account. Starboard keeps at least one administrator who can sign in, so you cannot lock yourself out.`,
      el("div", { class: "actions" }, readButton("Read the people", box, draw)), box));
  }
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

  // A list of ticked rows with one bar of actions: devices and API keys. A key is never shown, only the app it was made for.
  const tickList = ({ id, what, title, text, readLabel, caption, noun, columns, cells, verb, confirmTitle, confirmText, canTick }) => {
    const box = holder();
    const draw = async (into) => {
      const { rows } = await api(`/api/media-server/admin/${what}`);
      const chosen = new Set();
      const bar = el("div", { class: "selection-bar", role: "region", "aria-label": `Chosen ${noun}s in ${ov.name}`, hidden: true });
      const barText = el("span", { class: "selection-bar__text", "aria-live": "polite", text: "0 selected" });
      const go = el("button", { type: "button", class: "btn btn--danger" }, icon("trash-2"), verb);
      const clear = el("button", { type: "button", class: "btn btn--quiet", text: "Clear" });
      bar.append(barText, go, clear);
      const list = el("div", { class: "stack-2" });
      const paint = () => {
        list.replaceChildren(rows.length ? dataListTable({ caption, nameLabel: "Name", single: true, columns: columns.map(([key, label, col]) => ({ key, label, col })),
          rows: rows.map((r) => {
            const tick = el("input", { type: "checkbox", "aria-label": `Choose ${r.name || r.app}`, checked: chosen.has(r.id), disabled: !canTick(r) });
            tick.addEventListener("change", () => { if (tick.checked) chosen.add(r.id); else chosen.delete(r.id); paint(); document.querySelector(`#${id}-box [data-key="${CSS.escape(r.id)}"] input`)?.focus(); });
            return { key: r.id, selected: chosen.has(r.id), name: listName({ tick: el("label", { class: "list-name__pick" }, tick), name: r.name || r.app, sub: r.sub }), cells: cells(r) };
          }) }) : emptyState(`No ${noun}s`, `${ov.name} lists none.`));
        barText.textContent = `${chosen.size} selected`;
        bar.hidden = !chosen.size;
      };
      go.addEventListener("click", async () => {
        const ids = [...chosen];
        if (!(await confirmDialog({ title: confirmTitle(ids.length), confirm: verb, danger: true, message: confirmText }))) { go.focus(); return; }
        go.disabled = true;
        try {
          const r = await api(`/api/media-server/admin/${what}`, { method: "POST", body: { ids, what: what === "keys" ? "revoke" : "remove", confirm: true } });
          announce(r.said); say("success", "Done", r.said + (r.skipped.length ? `: ${r.skipped.map((x) => `${x.name || "one"} (${x.why.toLowerCase()})`).join(", ")}` : ""));
          await draw(into); into.querySelector("table")?.closest(".table-wrap")?.querySelector("input")?.focus();
        } catch (err) { say("danger", "That did not work", err.message); go.disabled = false; go.focus(); }
      });
      clear.addEventListener("click", () => { chosen.clear(); paint(); });
      into.replaceChildren(el("div", { class: "stack-2", id: `${id}-box` }, list, bar));
      paint();
    };
    return part2(id, title, text, readButton(readLabel, box, draw), box);
  };
  const when = (iso) => (iso ? formatDate(iso) : "Never");

  if (ov.parts.includes("playback")) parts.push(settingsPart("ma-playback", "playback", "Video conversion",
    "How the server converts video for a screen that cannot play it as it is. Each choice applies at once. The test of which kind works is in System, Overview.", "Read the video conversion settings"));
  if (ov.parts.includes("devices")) parts.push(tickList({ id: "ma-devices", what: "devices", title: "Devices", noun: "device", verb: "Sign out", canTick: () => true,
    text: "Every device that has signed in. Signing a device out makes it sign in again. Nothing on the device is touched.", readLabel: "Read the devices", caption: `Devices signed in to ${ov.name}`,
    columns: [["app", "App", "col-state"], ["when", "Last active", "col-date"]], cells: (r) => ({ app: [r.app, r.version].filter(Boolean).join(" "), when: when(r.seen) }),
    confirmTitle: (n) => `Sign out ${n === 1 ? "this device" : `these ${n} devices`}?`, confirmText: `Each device must sign in to ${ov.name} again.` }));
  if (ov.parts.includes("network")) parts.push(settingsPart("ma-network", "network", "Network and remote access",
    "Remote access and UPnP can be turned on or off here, and ask first. The ports and HTTPS are shown; change them in the server's own page.", "Read the network settings"));
  if (ov.parts.includes("keys")) parts.push(tickList({ id: "ma-keys", what: "keys", title: "API keys", noun: "key", verb: "Revoke", canTick: (r) => !r.own,
    text: "The apps that hold an API key. A key itself is never shown. The key Starboard uses cannot be chosen, so it cannot be revoked by mistake.", readLabel: "Read the API keys", caption: `API keys of ${ov.name}`,
    columns: [["own", "Used by", "col-state"], ["made", "Made", "col-date"]], cells: (r) => ({ own: r.own ? "Starboard" : "Another app", made: when(r.made) }),
    confirmTitle: (n) => `Revoke ${n === 1 ? "this key" : `these ${n} keys`}?`, confirmText: "The apps that use a revoked key stop working until they have a new one. This cannot be undone." }));
  if (ov.parts.includes("branding")) parts.push(settingsPart("ma-branding", "branding", "Server name and sign-in message",
    "The name shown when people choose a server, and a message on the sign-in page. Save applies it at once.", "Read the name and message"));
  if (ov.parts.includes("backups")) {
    const box = holder();
    const draw = async (into) => {
      const { rows } = await api("/api/media-server/admin/backups");
      const make = el("button", { type: "button", class: "btn" }, icon("archive"), "Make a backup now");
      make.addEventListener("click", async () => { make.disabled = true; await ask("/api/media-server/admin/backups", {}); make.disabled = false; make.focus(); });
      into.replaceChildren(rows.length ? table(`Backups of ${ov.name}`, ["Name", "Made", "Server"], rows.map((r) => el("tr", {}, el("th", { scope: "row", text: r.name }), el("td", { text: when(r.made) }), el("td", { text: r.what }))))
        : emptyState("No backups yet", `${ov.name} has made none.`), el("div", { class: "actions" }, make));
    };
    parts.push(part("ma-backups", "Backups", `Backups of ${ov.name}'s own data: its database and metadata. A restore restarts the server, so it stays in the server's own page. Needs Jellyfin 10.11 or later.`,
      el("div", { class: "actions" }, readButton("Read the backups", box, draw)), box));
  }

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

  root.replaceChildren(section("ms-admin", "Administration", `Run ${ov.name} from Starboard. Each part reads ${ov.name} only when you ask.`, said, ...parts));
}
