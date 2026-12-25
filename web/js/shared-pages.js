// The shared pages (DASH-857): Now playing, People, Libraries, Scheduled tasks, Backups, Devices and API keys, built once
// and filled by each app's adapter (starboard/shared_pages.py). An app page asks for them with sharedParts(app), or with
// an element holding data-shared-app="<app>" that startSharedPages draws as its own section. Each part reads the app
// only when a person asks (nothing runs at rest). A change asks first when it is risky, and asks for the Starboard
// password when it deletes; the server holds those rules and the page only shows them. What changed is said in words.
// Everything is drawn from the design system's data list, selection bar, notices and dialogs: no part of its own.
// A change that needs words (a library's name and folders, DASH-860) opens a slide-out with the shared settings form
// (schemaForm, settings-schema.js); its Save goes through the same gates, and the server checks it against the same schema.

const SHARED_ACTIONS = {  // action: [button words, icon, danger]
  stop: ["Stop", "octagon-x", true], pause: ["Pause", "pause"], resume: ["Resume", "play"], admin: ["Make administrator", "shield-check"],
  not_admin: ["End administrator", "shield-off"], remove: ["Remove", "trash-2", true], scan: ["Scan", "search"],
  refresh: ["Refresh everything", "refresh-cw"], run: ["Run now", "play"], make: ["Back up now", "archive"],
  sign_out: ["Sign out", "log-out", true], revoke: ["Revoke", "trash-2", true],
  add: ["Add", "plus"], edit: ["Change", "pencil"], access: ["Change access", "lock"], schedule: ["Change when", "calendar-clock"], test: ["Test", "plug"],
  empty_trash: ["Empty the trash", "brush-cleaning"],
};

// What a confirmation says, for the changes the server marks as risky. who: "this person" or "these 3 people".
const SHARED_ASKS = {
  "playing.stop": (app, who) => [`Stop ${who}?`, `The stream ends at once for the person watching. Their device stays signed in to ${app}.`],
  "people.pause": (app, who) => [`Pause ${who}?`, `A paused account cannot sign in to ${app} until you resume it. Nothing is deleted.`],
  "people.admin": (app, who) => [`Make ${who} an administrator?`, `An administrator can change every setting in ${app}, and add or remove people.`],
  "people.not_admin": (app, who) => [`End administrator for ${who}?`, `Starboard keeps at least one administrator who can sign in, so you cannot lock yourself out.`],
  "people.remove": (app, who) => [`Remove ${who} from ${app}?`, `${app} deletes the account and what it has watched. This cannot be undone. Films and series are not touched.`],
  "devices.sign_out": (app, who) => [`Sign out ${who}?`, `Each device must sign in to ${app} again. Nothing on it changes.`],
  "keys.revoke": (app, who) => [`Revoke ${who}?`, "The apps that use a revoked key stop working until they have a new one. This cannot be undone."],
  "libraries.refresh": (app, who) => [`Refresh everything in ${who}?`, `${app} reads every file and every picture and detail again. This can take a long time and uses the server's processor.`],
  "libraries.add": (app, who) => [`Add ${who} to ${app}?`, `${app} adds the library and scans its folder. A large folder can take a while and uses the server's processor.`],
  "libraries.edit": (app, who) => [`Change ${who}?`, `${app} scans the library again. Items in a folder you take away leave the library. The files stay on the disk.`],
  "libraries.remove": (app, who) => [`Remove ${who} from ${app}?`, `${app} forgets the library and what people have watched in it. This cannot be undone. The files in its folders stay on the disk.`],
  "libraries.empty_trash": (app, who) => [`Empty the trash in ${who}?`, `${app} forgets the items whose files have gone from the disk, and what people watched of them. This cannot be undone. No file is deleted.`],
  "people.access": (app, who) => [`Change access for ${who}?`, `${app} applies the new access at once. Anything they can no longer use is hidden from them. Nothing is deleted.`],
  "news_servers.add": (app, who) => [`Add ${who} to ${app}?`, `${app} starts using the server at once, with the password you gave.`],
  "news_servers.edit": (app, who) => [`Change ${who}?`, `${app} uses the new details at once. Downloads in progress carry on.`],
  "news_servers.remove": (app, who) => [`Remove ${who} from ${app}?`, `${app} forgets the server and its password. This cannot be undone. Downloads that need it stop until you add it again.`],
  "people.add": (app, who) => [`Add ${who} to ${app}?`, `${app} adds them with its usual rights. They sign in with their media server password.`],
  "invitations.remove": (app, who) => [`Remove ${who}?`, `Nobody can use the link any more. Accounts already made with it stay.`],
  "notifications.edit": (app, who) => [`Change ${who}?`, `${app} uses the new details for its next message.`],
  "categories.remove": (app, who) => [`Remove ${who} from ${app}?`, `Downloads in it stay where they are, without a category. Reelix cannot send to a category that is gone.`],
};
// Changes that make something new: offered under the list, never on a row.
const SHARED_NEW = ["add"];
// The slide-out's title for a change with a form. who: the row's name, or "these 3 people".
const SHARED_FORM_TITLES = { "libraries.add": () => "Add a library", "libraries.edit": (who) => `Change ${who}`, "people.access": (who) => `Access for ${who}`,
  "tasks.schedule": (who) => `When ${who} runs`, "categories.add": () => "Add a category", "categories.edit": (who) => `Change ${who}`,
  "news_servers.add": () => "Add a news server", "news_servers.edit": (who) => `Change ${who}`,
  "people.add": () => "Add people from Jellyfin", "invitations.add": () => "Make an invitation", "notifications.edit": (who) => who };

// What a library holds, in words (the media servers' own names for the kinds).
const SHARED_KINDS = { movies: "Films", tvshows: "Series", music: "Music", books: "Books", homevideos: "Home videos and photos", musicvideos: "Music videos",
  mixed: "Films and series together", photos: "Photos", boxsets: "Collections", playlists: "Playlists", livetv: "Live TV",
  audiobooks: "Audiobooks and books", podcasts: "Podcasts and radio", manga: "Manga", comics: "Comics" };

const SHARED_WHEN = (iso) => (iso ? formatDate(iso) : "Never");

// One entry for each idea: the words, the columns of its data list, and how a row is drawn. pick: rows are chosen with
// tick boxes and changed from the selection bar; otherwise each row has its own buttons.
const SHARED_IDEAS = {
  playing: { lead: (a) => `What is playing on ${a} now. Stop ends a stream for the person watching.`, read: "Read what is playing", noun: ["stream", "streams"],
    empty: (a) => ["Nothing is playing", `Nobody is watching or listening on ${a} now.`], pick: true,
    name: (r) => ({ name: r.title, sub: `${r.user || "Someone"} on ${r.device || "a device"}` }),
    columns: [["app", "App", "col-state"], ["state", "State", "col-state"]],
    cells: (r) => ({ app: r.app, state: listStatus(r.paused ? chip("Paused", "muted", "pause") : chip(r.progress != null ? `Playing, ${r.progress}%` : "Playing", "info", "play"),
      r.converting ? chip("Converting", "warning", "cpu") : null) }) },
  people: { lead: (a) => `Pause or resume an account, make or end an administrator, change what each can use, or remove an account in ${a}. Starboard keeps at least one administrator who can sign in.`,
    read: "Read the people", noun: ["person", "people"], empty: (a) => ["Nobody found", `${a} has no accounts.`], pick: true, search: "Search people",
    all: { add: "Add people from Jellyfin" },
    name: (r) => ({ name: r.name, sub: r.expires !== undefined ? (r.expires ? `Access ends ${formatDate(r.expires)}` : "Access never ends") : `Last active: ${r.seen ? formatDate(r.seen) : "never"}` }),
    columns: [["rights", "Rights", "col-state"], ["state", "State", "col-state"]],
    cells: (r) => ({ rights: r.admin ? "Administrator" : "Person",
      state: listStatus(r.paused ? chip("Paused", "warning", "pause") : chip("Active", "success", "circle-check"), r.hidden ? chip("Hidden", "muted", "eye-off") : null) }) },
  libraries: { lead: (a, acts = []) => "Each library with its folders. Scan checks for new and changed files." + (acts.includes("refresh") ? " Refresh everything reads every file again." : ""), read: "Read the libraries",
    noun: ["library", "libraries"], empty: (a) => ["No libraries yet", `${a} has no libraries.`], all: { scan: "Scan every library", empty_trash: "Empty the trash in every library", add: "Add a library" },
    name: (r) => ({ name: r.name, sub: (r.folders || []).join(", ") }),
    columns: [["type", "Kind", "col-state"], ["count", "Items", "col-state"]],
    cells: (r) => ({ type: SHARED_KINDS[r.type] || r.type, count: r.count != null ? r.count.toLocaleString("en-GB") : "Not counted" }) },
  tasks: { lead: (a, acts = []) => `What ${a} does by itself, and when. Run now starts one at once.` + (acts.includes("schedule") ? " Change when sets the time it runs." : "")
    + (acts.includes("pause") ? " Pause stops it starting new work; what is running finishes." : ""), read: "Read the scheduled tasks", noun: ["task", "tasks"],
    empty: (a) => ["No tasks", `${a} lists no scheduled tasks.`],
    name: (r) => ({ name: r.name, sub: [r.group, r.last ? `Last: ${r.last}` : ""].filter(Boolean).join(" · ") }),
    columns: [["when", "Runs", "col-state"], ["state", "State", "col-state"]],
    cells: (r) => ({ when: r.when, state: r.state === "running" ? chip("Running now", "info", "loader") : r.state === "paused" ? chip("Paused", "warning", "pause") : chip("Not running", "muted", "circle") }),
    off: (r, action) => action === "run" && r.state === "running" },
  backups: { lead: (a) => `Backups of ${a}'s own data. A restore restarts the app, so it stays in the app's own page.`, read: "Read the backups", noun: ["backup", "backups"],
    empty: (a) => ["No backups yet", `${a} has made none.`], all: { make: "Back up now" }, rowless: true,
    name: (r) => ({ name: r.name, sub: r.what || "" }), columns: [["made", "Made", "col-date"]], cells: (r) => ({ made: SHARED_WHEN(r.made) }) },
  devices: { lead: (a) => `Every device that has signed in to ${a}. A device you sign out has to sign in again.`, read: "Read the devices", noun: ["device", "devices"],
    empty: (a) => ["No devices", `${a} lists none.`], pick: true,
    name: (r) => ({ name: r.name || r.app, sub: r.user ? `Last used by ${r.user}` : "" }),
    columns: [["app", "App", "col-state"], ["seen", "Last active", "col-date"]], cells: (r) => ({ app: [r.app, r.version].filter(Boolean).join(" "), seen: SHARED_WHEN(r.seen) }) },
  keys: { lead: () => "The apps that hold an API key. A key itself is never shown. The key Starboard uses cannot be chosen, so it cannot be revoked by mistake.",
    read: "Read the API keys", noun: ["key", "keys"], empty: (a) => ["No keys", `${a} lists none.`], pick: true, canPick: (r) => !r.own,
    name: (r) => ({ name: r.app || "An app", sub: "" }), columns: [["own", "Used by", "col-state"], ["made", "Made", "col-date"]],
    cells: (r) => ({ own: r.own ? "Starboard" : "Another app", made: SHARED_WHEN(r.made) }) },
  // The download apps (DASH-861): each category and the folder its downloads go to, as the app sees it.
  categories: { lead: (a) => `Reelix sends each download to ${a} with a category. Each category can have a folder of its own.`, read: "Read the categories",
    noun: ["category", "categories"], empty: (a) => ["No categories yet", `${a} has no categories.`], all: { add: "Add a category" },
    name: (r) => ({ name: r.name, sub: "" }), columns: [["folder", "Folder", "col-state"]],
    cells: (r) => ({ folder: r.folder || "The app's own downloads folder" }) },
  // News servers for SABnzbd and NZBGet (DASH-861): a password is never shown. Test tries a saved server.
  news_servers: { lead: (a) => `The Usenet servers ${a} downloads from. Test signs in to one as ${a} would.`, read: "Read the news servers",
    noun: ["news server", "news servers"], empty: (a) => ["No news servers yet", `${a} has no news server, so it cannot download.`], all: { add: "Add a news server" },
    name: (r) => ({ name: r.name, sub: r.name !== r.host ? r.host : "" }),
    columns: [["where", "Port", "col-state"], ["state", "State", "col-state"]],
    cells: (r) => ({ where: `${r.port}${r.ssl ? ", encrypted" : ""}, ${r.connections} connections`,
      state: r.on ? chip("In use", "success", "circle-check") : chip("Off", "muted", "circle") }) },
  // Wizarr's invitations (DASH-864): a link someone opens to make their own account on the media server.
  invitations: { lead: (a) => `Links ${a} makes for people to join your media server. Remove ends a link; accounts made with it stay.`, read: "Read the invitations",
    noun: ["invitation", "invitations"], empty: (a) => ["No invitations", `${a} has no invitations.`], all: { add: "Make an invitation" },
    name: (r) => ({ name: r.name, sub: r.used_by ? `Used by ${r.used_by}` : (r.lasts ? `Access lasts ${r.lasts}` : "") }),
    columns: [["state", "State", "col-state"], ["expires", "Link ends", "col-date"]],
    cells: (r) => ({ state: r.state === "pending" ? chip("Not used yet", "info", "mail") : r.state === "expired" ? chip("Ended", "muted", "clock") : chip(r.state === "used" ? "Used" : (r.state || "Listed"), "success", "circle-check"),
      expires: r.expires ? formatDate(r.expires) : "When you remove it" }) },
  // Seerr's notifications (DASH-864): a token or webhook address is never shown; Change keeps the saved one.
  notifications: { lead: (a) => `How ${a} tells people about requests. Change sets one up and turns it on or off. Test sends a message now.`, read: "Read the notifications",
    noun: ["notification", "notifications"], empty: (a) => ["No notifications", `${a} lists none.`],
    name: (r) => ({ name: r.name, sub: r.ready ? "" : "Not set up yet" }), columns: [["state", "State", "col-state"]],
    cells: (r) => ({ state: r.on ? chip("On", "success", "circle-check") : chip("Off", "muted", "circle") }),
    off: (r, action) => action === "test" && !r.ready },
};

// The parts for one app, as h3 blocks to put in a section. say(tone, title, text) shows the result (a live region the
// caller owns). Gives [] when the app has no adapter or is not set up.
async function sharedParts(app, say, { skip = [] } = {}) {
  const ov = await api(`/api/shared/${encodeURIComponent(app)}`);
  if (!ov.ready) return [];
  return ov.ideas.filter((i) => SHARED_IDEAS[i.id] && !skip.includes(i.id)).map((i) => sharedPart(ov, i, say));
}

function sharedPart(ov, idea, say) {
  const spec = SHARED_IDEAS[idea.id];
  const base = `/api/shared/${encodeURIComponent(ov.app)}/${idea.id}`;
  const id = `sp-${ov.app}-${idea.id}`.replace(/[^a-z0-9-]/gi, "-");
  const risk = Object.fromEntries(idea.actions.map((a) => [a.id, a.risk]));
  // Not a live region: a whole list is never read out on each redraw (DASH-887). Read says how many in the announcer.
  const box = el("div", { class: "stack-2", id: `${id}-box` });
  const count = (n) => `${n} ${spec.noun[n === 1 ? 0 : 1]}`;

  const forms = Object.fromEntries(idea.actions.map((a) => [a.id, !!a.form]));
  const whoOf = (ids, names) => (ids.length === 0 ? (idea.id === "libraries" ? "every library" : ov.name) : ids.length === 1 ? (names[0] || `this ${spec.noun[0]}`) : `these ${count(ids.length)}`);
  // The gates the server asks for: a confirmation, then the password for a delete. Adds them to body; false if the
  // person stopped. The words come from SHARED_ASKS; the server checks both again.
  const gate = async (action, who, body) => {
    if (risk[action] === "confirm" || risk[action] === "password") {
      const [title, message] = (SHARED_ASKS[`${idea.id}.${action}`] || ((a) => [`${SHARED_ACTIONS[action][0]}?`, `This changes ${a}.`]))(ov.name, who);
      if (!(await confirmDialog({ title, message, confirm: SHARED_ACTIONS[action][0], danger: !!SHARED_ACTIONS[action][2], careful: true }))) return false;
      body.confirmed = true;
    }
    if (risk[action] === "password") {
      const pw = passwordInput(`${id}-password`);
      const ok = await confirmDialog({ title: NEED_PASSWORD, confirm: "Continue", message: `${SHARED_ACTIONS[action][0]} needs your password again. Starboard checks it and keeps nothing.`, fields: [passwordField(pw)] });
      if (!ok || !pw.value) return false;
      body.password = pw.value;
    }
    return true;
  };
  const tell = (r) => {
    const skipped = r.skipped?.length ? `: ${r.skipped.map((x) => `${x.name || "one"} (${x.why.toLowerCase()})`).join(", ")}` : "";
    say("success", "Done", r.said + skipped);  // said once, in the page's own polite status (DASH-887: it was said twice)
  };

  // A change with a form: the slide-out with the shared settings form, filled with what the app holds now. Save
  // passes the gates, then the change; the slide-out closes when it is done. Resolves true when something changed.
  const changeWithForm = (action, ids, names, btn) => new Promise((resolve) => {
    let changed = false;
    let secrets = new Set();
    const held = {};  // a secret typed into a form that makes something new waits for Save changes (it saves on its own elsewhere)
    let heldPassword = null;
    const title = (SHARED_FORM_TITLES[`${idea.id}.${action}`] || (() => SHARED_ACTIONS[action][0]))(whoOf(ids, names));
    const panel = sidePanel({ title, opener: btn, wide: true, body: [el("p", { class: "muted", text: `Asking ${ov.name}…` })],
      onClose: () => setTimeout(() => resolve(changed), 20) });  // after the slide-out gives focus back, so the caller's focus wins
    const send = async (step, body) => {
      if (step === "open") {
        const view = await api(`${base}/${action}/form`, { method: "POST", body: { ids } });
        secrets = new Set(view.schema.groups.flatMap((g) => g.fields.filter((f) => f.kind === "secret").map((f) => f.key)));
        // A form that makes something new waits for Save changes, even with choices only (DASH-864: Make an invitation).
        if (SHARED_NEW.includes(action)) for (const g of view.schema.groups) g.save = "group";
        return view;
      }
      if (step === "test") return api(`${base}/${action}/test`, { method: "POST", body: { ids, values: { ...body.values, ...held } } });
      if (step !== "save") return null;
      const vals = body.values || {};
      if (SHARED_NEW.includes(action) && Object.keys(vals).length && Object.keys(vals).every((k) => secrets.has(k))) {
        Object.assign(held, Object.fromEntries(Object.entries(vals).map(([k, v]) => [k, v?.value ?? v])));
        heldPassword = body.password || heldPassword;
        return { done: [], restart_needed: false };
      }
      const sent = { ids, values: { ...held, ...vals } };
      const given = body.password || heldPassword;  // the form asked for Starboard's password already (a secret or an address)
      if (given) Object.assign(sent, { password: given, confirmed: true });
      else if (!(await gate(action, vals.name || vals.host || whoOf(ids, names), sent))) return null;
      const r = await api(`${base}/${action}`, { method: "POST", body: sent });
      changed = true;
      tell(r);
      setTimeout(() => panel.close(), 0);
      return r;
    };
    schemaForm({ app: ov.app, page: action, heading: 3, send, folderApp: ov.app, what: title.toLowerCase(), id: `${id}-${action}` })
      .then((form) => panel.setBody([form]))
      .catch((err) => panel.setBody([notice("warning", `${ov.name} did not answer`, err.message)]));
  });

  // A change: the confirmation and the password when the server asks for them, then the change and its words.
  const change = async (action, ids, names, btn) => {
    if (forms[action]) return changeWithForm(action, ids, names, btn);
    const body = { ids };
    if (!(await gate(action, whoOf(ids, names), body))) { btn.focus(); return false; }
    btn.disabled = true;
    try {
      tell(await api(`${base}/${action}`, { method: "POST", body }));
      return true;
    } catch (err) { say("danger", "That did not work", err.message); return false; }
    finally { btn.disabled = false; }
  };
  const button = (action, extra = "", attrs = {}) => {
    const [words, ic, danger] = SHARED_ACTIONS[action];
    return el("button", { type: "button", class: danger ? "btn btn--danger" : "btn", ...attrs }, icon(ic), words, extra ? el("span", { class: "visually-hidden", text: extra }) : null);
  };

  const draw = async () => {
    const { rows } = await api(base);
    const chosen = new Set();
    let query = "";
    const tail = [];
    for (const [action, words] of Object.entries(spec.all || {})) {
      if (!risk[action]) continue;
      const b = el("button", { type: "button", class: "btn", "data-action": action }, icon(SHARED_ACTIONS[action][1]), words);
      // Stopped or closed: the slide-out or dialog has given focus back to this button. Done: the same button, drawn again (DASH-887).
      b.addEventListener("click", async () => { if (await change(action, [], [], b)) { await draw(); ($(`#${id}-box [data-action="${action}"]`) || $(`#${id}-read`))?.focus(); } });
      tail.push(b);
    }
    const list = el("div", { class: "stack-2" });
    const counted = el("p", { class: "small muted", role: "status", id: `${id}-count` });
    const find = spec.search ? el("input", { type: "search", id: `${id}-find`, class: "input", autocomplete: "off" }) : null;
    const picks = spec.pick ? idea.actions.map((a) => a.id).filter((a) => !SHARED_NEW.includes(a)) : [];  // add is under the list (DASH-864)
    const barText = el("span", { class: "selection-bar__text", "aria-live": "polite", text: "0 selected" });
    const bar = el("div", { class: "selection-bar", role: "region", "aria-label": `Chosen ${spec.noun[1]} in ${ov.name}`, hidden: true }, barText);
    picks.forEach((action) => {
      const b = button(action);
      b.addEventListener("click", async () => {
        const ids = [...chosen];
        if (await change(action, ids, ids.map((k) => spec.name(rows.find((r) => r.id === k) || {}).name), b)) { await draw(); ($(`#${id}-find`) || $(`#${id}-read`))?.focus(); }
      });
      bar.append(b);
    });
    if (picks.length) {
      const clear = el("button", { type: "button", class: "btn btn--quiet", text: "Clear" });
      clear.addEventListener("click", () => { chosen.clear(); paint(); (find || $(`#${id}-read`))?.focus(); });
      bar.append(clear);
    }
    const paint = () => {
      const q = query.trim().toLowerCase();
      const shown = rows.filter((r) => !q || spec.name(r).name.toLowerCase().includes(q));
      if (find) counted.textContent = q ? `${shown.length} of ${count(rows.length)}` : count(rows.length);
      const pickable = shown.filter((r) => !spec.canPick || spec.canPick(r));
      let all = null;
      if (picks.length && pickable.length > 1) {
        all = el("input", { type: "checkbox", id: `${id}-all`, checked: pickable.every((r) => chosen.has(r.id)) });
        all.indeterminate = pickable.some((r) => chosen.has(r.id)) && !all.checked;
        all.addEventListener("change", () => { pickable.forEach((r) => (all.checked ? chosen.add(r.id) : chosen.delete(r.id))); paint(); $(`#${id}-all`)?.focus(); });
      }
      const [emptyTitle, emptyText] = spec.empty(ov.name);
      list.replaceChildren(shown.length ? el("div", { class: "stack-2" },
        all ? el("label", { class: "check" }, all, el("span", { text: "Choose all shown" })) : null,
        dataListTable({ caption: `${idea.title} in ${ov.name}`, nameLabel: "Name", single: spec.pick || spec.rowless || idea.actions.length < 2, wide: !spec.pick && !spec.rowless && idea.actions.length > 1,
          columns: spec.columns.map(([key, label, col]) => ({ key, label, col })),
          rows: shown.map((r) => {
            const words = spec.name(r);
            let tick = null;
            if (picks.length) {
              const box = el("input", { type: "checkbox", "aria-label": `Choose ${words.name}`, checked: chosen.has(r.id), disabled: spec.canPick ? !spec.canPick(r) : false });
              box.addEventListener("change", () => { if (box.checked) chosen.add(r.id); else chosen.delete(r.id); paint(); document.querySelector(`#${id}-box [data-key="${CSS.escape(r.id)}"] input`)?.focus(); });
              tick = el("label", { class: "list-name__pick" }, box);
            }
            const actions = spec.pick || spec.rowless ? [] : idea.actions.filter((a) => !SHARED_NEW.includes(a.id) && (!r.can || r.can.includes(a.id))).map((a) => {
              const b = button(a.id, ` ${words.name}`, { disabled: spec.off ? spec.off(r, a.id) : false, "data-action": a.id });
              // Done: focus goes back to the same button on the same row, drawn again (DASH-863); else the row's first that is on
              // (a task that runs has Run now off, DASH-890), else Read.
              const row = () => `#${id}-box [data-key="${CSS.escape(r.id)}"]`;
              b.addEventListener("click", async () => { if (await change(a.id, [r.id], [words.name], b)) { await draw(); ([...document.querySelectorAll(`${row()} button[data-action="${a.id}"]`)].find((x) => !x.disabled) || [...document.querySelectorAll(`${row()} button`)].find((x) => !x.disabled) || $(`#${id}-read`))?.focus(); } });
              return b;
            });
            return { key: r.id, selected: chosen.has(r.id), name: listName({ tick, name: words.name, sub: words.sub || null }), cells: spec.cells(r), actions };
          }) })) : emptyState(q ? "Nobody found" : emptyTitle, q ? "No one has that name. Clear the search to show everyone." : emptyText));
      barText.textContent = `${chosen.size} selected`;
      bar.hidden = !chosen.size;
    };
    if (find) find.addEventListener("input", () => { query = find.value; paint(); });
    box.replaceChildren(...[...(find ? [el("label", { for: `${id}-find`, class: "label", text: spec.search }), find, counted] : []), list,
      picks.length ? bar : null, tail.length ? el("div", { class: "actions" }, tail) : null].filter(Boolean));
    paint();
    return rows.length;
  };

  const read = el("button", { type: "button", class: "btn", id: `${id}-read` }, icon("refresh-cw"), spec.read);
  read.addEventListener("click", async () => {
    read.disabled = true;
    box.replaceChildren(el("p", { class: "muted", text: `Asking ${ov.name}…` }));
    try { announce(`${ov.name}: ${count(await draw())}`); } catch (err) { box.replaceChildren(notice("warning", `${ov.name} did not answer`, err.message)); }
    finally { read.disabled = false; read.focus(); }
  });
  return el("div", { class: "stack-2", "data-part": idea.id, "data-shared": idea.id },
    el("h3", { id: `${id}-h`, text: idea.title }), el("p", { class: "small muted", text: spec.lead(ov.name, idea.actions.map((x) => x.id)) }), el("div", { class: "actions" }, read), box);
}

// The Version row, the same on every app page: what the container runs and what the last update check found. Read when
// the page opens (it asks Docker, never the app's registry). Put it in with versionRow(appId) wherever an app's page is.
function versionRow(app) {
  const value = el("span", { class: "num", text: "Asking…" });
  const hint = el("span", { class: "setting__hint" });
  const row = el("li", { class: "setting", "data-shared": "version" },
    el("div", { class: "setting__text" }, el("span", { class: "setting__label", text: "Version" }), hint), el("div", { class: "setting__control" }, value));
  api(`/api/shared/${encodeURIComponent(app)}/version`).then((v) => {
    value.textContent = v.version || "Not reported";
    if (v.update === true) hint.replaceChildren(chip(v.said, "info", "circle-arrow-up"), " ", el("a", { href: "/settings-updates.html#up-apps", text: "Update it in Settings, Updates" }));
    else hint.textContent = v.said;
  }).catch((err) => { value.textContent = "Not reported"; hint.textContent = err.message; });
  return el("ul", { class: "settings-rows", "aria-label": "Version" }, row);
}

// An app page's own sections, for an element with data-shared-app="<app id>": the Version row (every app), then the
// shared parts when the app has an adapter, so every app page shows both the same way.
async function startSharedPages() {
  for (const root of document.querySelectorAll("[data-shared-app]")) await drawSharedPages(root, root.dataset.sharedApp);
}

// The Version row and the shared parts of one app, drawn into root: for a page that knows the app only once it has asked
// Starboard (Settings, Downloads, Usenet: SABnzbd or NZBGet, DASH-861).
async function drawSharedPages(root, app) {
  const said = el("div", { class: "stack-2", role: "status", "aria-live": "polite", tabindex: "-1" });
  const say = (tone, title, text) => said.replaceChildren(notice(tone, title, text));
  let parts = [];
  try { parts = await sharedParts(app, say); } catch (err) { parts = [notice("warning", "Some parts did not load", err.message)]; }
  root.removeAttribute("aria-busy");
  root.replaceChildren(section(`sp-${app}-version`, "Version and updates", "What runs now, and what the last update check found.", versionRow(app)),
    ...(parts.length ? [section(`sp-${app}`, "Administration", "Each part reads the app only when you ask.", said, ...parts)] : []));
}
