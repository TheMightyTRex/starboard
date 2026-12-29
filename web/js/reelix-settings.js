// Reelix's own settings, with forms drawn from Reelix's own description of each setting (/{kind}/schema), so a field
// Reelix adds shows here without a Starboard update (DASH-154 to 156). Since DASH-779 (25 December 2026) each part is on
// the page of its job (Indexers, Download apps, Media folders and others); a page names the parts it shows with
// data-reelix-sections, and Settings, Reelix is a list of links to them.
// Reelix keeps these behind its admin password. Starboard keeps only a manager key, so the first change of a visit
// asks for the password. Starboard signs in to Reelix with it and keeps that sign-in, never the password, for this
// browser's session: 15 minutes unused, an hour at most, and until you sign out (starboard/reelix_admin.py). The
// browser keeps nothing; it only knows the sign-in is kept. Uses field, section, notice and switchRow from
// settings-core.js, which loads first. 8 November 2026.

const rxHeld = { open: false, user: "admin" };
let rxAbout = null;
let rxGate = null;  // one password question at a time; the other requests wait for its answer

function rxForget() {
  rxHeld.open = false;
}

function rxHold(user) {
  rxHeld.open = true;
  rxHeld.user = user || "admin";
}

// The words in place of a locked section's settings; the mark lets a kept sign-in open it (rxAutoOpen).
function rxLockedNote() {
  return el("p", { class: "small muted", "data-rx-locked": "", text: "Reelix keeps these behind its admin password, so Starboard asks for it once for each visit." });
}

// Once the password is given for this visit, a locked section opens by itself: at once when the sign-in is kept, and
// as soon as another section is opened with the password.
function rxAutoOpen(body, open) {
  const go = () => { if (body.querySelector("[data-rx-locked]")) open(); };
  if (rxHeld.open) queueMicrotask(go);
  document.addEventListener("rx-open", go);
}

// The password dialog: what it is for, where it goes, and what is kept. Resolves { password, user } or null.
async function rxAskPassword(what, error = "") {
  const pw = el("input", { class: "input", type: "password", autocomplete: "current-password", id: "rx-password" });
  const user = el("input", { class: "input", type: "text", autocomplete: "username", value: rxHeld.user || "admin", id: "rx-user", spellcheck: "false" });
  const pwField = field("Reelix password", pw, { required: true,
    hint: "If Starboard set Reelix up, it is the same as your Starboard password." });
  const more = el("details", { class: "disclosure" }, el("summary", { text: "Another Reelix user" }),
    el("div", { class: "disclosure__body" }, field("Reelix user name", user, { hint: "A Reelix user with admin rights. Starboard set Reelix up with the user admin." })));
  if (error) queueMicrotask(() => setError(pw, error));
  const where = rxAbout?.address ? ` at ${rxAbout.address}` : "";
  const message = el("div", { class: "stack-2" },
    el("p", { text: `To ${what}, Starboard signs in to Reelix${where}.` }),
    el("p", { class: "small muted", text: "You enter it once for this visit. Starboard keeps the sign-in, not the password, for 15 minutes after you last use it and an hour at most. Signing out ends it." }));
  setTimeout(() => pw.focus(), 50);
  const ok = await confirmDialog({ title: "Enter your Reelix password", message, confirm: "Continue", fields: [pwField, more] });
  if (!ok || !pw.value) return null;
  return { password: pw.value, user: user.value.trim() || "admin" };
}

// One call to Reelix's admin settings through Starboard. Uses the sign-in kept for this visit, or asks for the
// password when there is none, and again when Reelix refuses it. Returns the answer, or null when the person cancelled.
async function rxCall(kind, action, body, what) {
  return rxPost(`/api/reelix/admin/${kind}/${action}`, body, what);
}

// The same, for any Starboard route that signs in to Reelix (the settings pages drawn from a schema).
async function rxPost(path, body, what) {
  let error = "";
  for (let tries = 0; tries < 4; tries++) {
    while (rxGate) { if (await rxGate === "cancel") return null; }
    let creds = {};
    let release = null;
    if (!rxHeld.open) {
      rxGate = new Promise((r) => { release = r; });
      creds = await rxAskPassword(what, error);
      if (!creds) { rxGate = null; release("cancel"); return null; }
    }
    try {
      const out = await api(path, { method: "POST", body: { ...body, ...creds } });
      if (release) { rxHold(creds.user); document.dispatchEvent(new Event("rx-open")); }
      return out;
    } catch (e) {
      if (e.status === 401 || e.status === 429) { error = release ? e.message : ""; rxForget(); if (e.status === 429) throw e; continue; }
      throw e;
    } finally {
      if (release) { rxGate = null; release("done"); }
    }
  }
  return null;
}

// A list of short words (file types, countries, formats) as the design system's tag input (20 November 2026): Enter or a
// comma adds each, and each has its own Remove button. read() gives them joined with commas, as Reelix's forms take
// them, with anything still in the box. The list is named like the field; field() labels the box, the first input.
const TAG_HINT = "Press Enter or a comma after each one.";
function tagInput(label, words, id = null) {
  const hidden = el("input", { type: "hidden" });
  hidden.value = words.join(",");
  const input = el("input", { class: "tag-input__field", id, type: "text", autocomplete: "off", spellcheck: "false" });
  const wrap = el("div", {}, el("div", { class: "tag-input", "data-tag-input": "" },
    el("ul", { class: "tag-input__list", "aria-label": label }, words.map((w) => el("li", { "data-value": w, text: w }))), input, hidden));
  SharedComponents.setupTagInputs(wrap);
  return { node: wrap, read: () => [hidden.value, input.value.trim()].filter(Boolean).join(",") };
}
const listWords = (v) => (Array.isArray(v) ? v : String(v ?? "").split(",")).map((x) => String(x).trim()).filter(Boolean);

// Forms from the schema ------------------------------------------------------------------------------------------

// Reelix's field kinds as the library's fields: text, url and path inputs, secrets, numbers, switches, selects,
// several choices as ticks, and lists as one line with commas. Advanced fields go under More settings.
function rxSchemaForm(fields, values = {}, { editing = false } = {}) {
  const read = [];
  const make = (f) => {
    const v = values[f.name] !== undefined ? values[f.name] : f.default;
    const hint = f.help ? f.help.replace(/`/g, "") : "";
    if (f.type === "bool") {
      const input = el("input", { type: "checkbox", checked: !!v });
      read.push(() => [f.name, input.checked]);
      return switchRow(f.label, hint, input);
    }
    if (f.type === "select") {
      const select = el("select", { class: "select" },
        f.required ? null : el("option", { value: "", text: "Not set" }),
        (f.options || []).map((o) => el("option", { value: String(o.value), text: String(o.label ?? o.value), selected: String(o.value) === String(v) })));
      read.push(() => [f.name, select.value]);
      return field(f.label, select, { hint, required: f.required });
    }
    if (f.type === "multi_select") {
      const chosen = new Set((Array.isArray(v) ? v : []).map(String));
      const boxes = (f.options || []).map((o) => ({ o, input: el("input", { type: "checkbox", checked: chosen.has(String(o.value)) }) }));
      read.push(() => [f.name, boxes.filter((b) => b.input.checked).map((b) => b.o.value)]);
      return el("fieldset", { class: "field" }, el("legend", { text: f.label }), hint ? el("span", { class: "hint", text: hint }) : null,
        el("div", { class: "stack-1" }, boxes.map((b) => el("label", { class: "check" }, b.input, el("span", { class: "check__text", text: String(b.o.label ?? b.o.value) })))));
    }
    if (f.type === "list") {
      const tags = tagInput(f.label, listWords(v));
      read.push(() => [f.name, tags.read()]);
      return field(f.label, tags.node, { hint: [hint, TAG_HINT].filter(Boolean).join(" "), required: f.required });
    }
    const input = el("input", { class: "input", spellcheck: "false", autocomplete: "off" });
    if (f.type === "secret") {
      input.type = "password";
      input.autocomplete = "new-password";
      if (editing) input.placeholder = "Saved: leave empty to keep it";
    } else if (f.type === "number") {
      input.type = "text";
      input.inputMode = "decimal";
      input.value = v ?? "";
    } else {
      input.type = f.type === "url" ? "url" : "text";
      input.value = v ?? "";
    }
    if (f.placeholder && !input.placeholder) input.placeholder = f.placeholder;
    read.push(() => [f.name, f.type === "secret" && !input.value && editing ? "********" : input.value]);
    return field(f.label, input, { hint, required: f.required && !(editing && f.type === "secret") });
  };
  const main = fields.filter((f) => !f.advanced).map(make);
  const extra = fields.filter((f) => f.advanced).map(make);
  const node = el("div", { class: "stack-4" }, main,
    extra.length ? el("details", { class: "disclosure" }, el("summary", { text: "More settings" }), el("div", { class: "disclosure__body stack-4" }, extra)) : null);
  return { node, values: () => Object.fromEntries(read.map((r) => r())) };
}

function rxTestResult(result) {
  if (!result) return null;
  const checks = (result.checks || []).filter((c) => c.message || !c.ok);
  return notice(result.ok ? "success" : "danger", result.ok ? "The test passed" : "The test did not pass", result.message || "",
    checks.length ? el("ul", { class: "small" }, checks.map((c) => el("li", { text: `${c.ok ? "Passed" : "Failed"}: ${c.name}${c.message ? `. ${c.message}` : ""}` }))) : null);
}

// The side panel to add or change one: name, on or off, the schema's fields, then Test and Save.
function rxEditPanel(kind, words, schema, existing, done, onRemove = null) {
  const editing = !!existing;
  const name = el("input", { class: "input", type: "text", value: existing?.name || schema.name, autocomplete: "off" });
  const on = el("input", { type: "checkbox", checked: existing ? existing.enabled : true });
  const priority = el("input", { class: "input", type: "text", inputMode: "numeric", value: String(existing?.priority ?? 25) });
  const form = rxSchemaForm(schema.fields || [], existing?.settings || {}, { editing });
  const status = el("div", { class: "stack-2", "aria-live": "polite" });
  const item = () => ({ id: existing?.id, implementation: schema.implementation, name: name.value.trim(), enabled: on.checked,
    priority: Number(priority.value) || 25, settings: form.values() });
  const test = el("button", { type: "button", class: "btn", text: "Test" });
  const save = el("button", { type: "button", class: "btn btn--primary", text: "Save" });
  const busy = (b) => { test.disabled = save.disabled = b; };
  test.addEventListener("click", async () => {
    busy(true); status.replaceChildren(el("p", { class: "muted", text: "Testing…" }));
    try { const r = await rxCall(kind, "test", { item: item() }, `test ${name.value || schema.name}`); status.replaceChildren(r ? rxTestResult(r) : ""); }
    catch (e) { status.replaceChildren(notice("danger", "Reelix could not test it", e.message)); }
    finally { busy(false); }
  });
  save.addEventListener("click", async () => {
    if (!name.value.trim()) { setError(name, "Give it a name"); name.focus(); return; }
    setError(name, "");
    busy(true); status.replaceChildren(el("p", { class: "muted", text: "Saving…" }));
    try {
      const r = await rxCall(kind, "save", { item: item() }, `save ${name.value}`);
      if (!r) { status.replaceChildren(); return; }
      panel.close();
      done(r);
      announce(`${r.saved?.name || name.value} saved`);  // the list shows it; said to screen readers (DASH-309)
    } catch (e) { status.replaceChildren(notice("danger", "Not saved", e.message)); }
    finally { if (save.isConnected) busy(false); }
  });
  const about = schema.description ? el("p", { class: "small muted", text: schema.description }) : null;
  const panel = sidePanel({ title: editing ? `Change ${existing.name}` : `Add ${schema.name}`, wide: true,
    body: [el("div", { class: "stack-4" }, about,
      field("Name", name, { required: true, hint: `The name Starboard and Reelix show for this ${words.one}.` }),
      switchRow("Active", `Reelix uses this ${words.one} while it is active.`, on),
      form.node,
      el("details", { class: "disclosure" }, el("summary", { text: "Order" }), el("div", { class: "disclosure__body" },
        field("Priority", priority, { hint: "From 1 to 50. Lower comes first when two give the same thing." }))),
      status)],
    foot: [save, test] });
  // Settings pattern 8: Remove sits in the slide-out's foot, apart on the right, and asks first.
  if (editing && onRemove) {
    const remove = el("button", { type: "button", class: "btn btn--danger" }, icon("trash-2"), "Remove");
    remove.addEventListener("click", () => onRemove(panel));
    panel.setFoot([save, test, remove]);
  }
  return panel;
}

// The list of what can be added: a search box, and for sites, whether they need an account. Choosing one opens
// its form.
function rxAddPanel(kind, words, catalogue, chosen, { have = [], suggested = [] } = {}) {
  const query = el("input", { class: "input", type: "search", placeholder: `Search ${catalogue.length} ${words.many}`, "aria-label": `Search ${words.many}` });
  const privacy = kind === "indexers" ? segmentedFilter({ name: "rx-privacy", label: "Account",
    options: [["all", "All"], ["public", "No account needed"], ["account", "Needs an account"]], value: "all" }) : null;
  const english = el("input", { type: "checkbox", checked: kind === "indexers" && catalogue.length > 10 });
  const onlyEnglish = kind === "indexers" && catalogue.length > 10 ? el("label", { class: "check" }, english, el("span", { class: "check__text", text: "Only sites in English" })) : null;
  const added = new Set(have.map((i) => i.implementation));
  const first = new Set(suggested);
  const list = el("ul", { class: "rx-picks", role: "list" });
  const count = el("p", { class: "small muted", "aria-live": "polite" });
  const draw = () => {
    const q = query.value.trim().toLowerCase();
    const p = privacy ? $("input:checked", privacy).value : "all";
    const found = catalogue.filter((c) => (!q || `${c.name} ${c.description}`.toLowerCase().includes(q))
      && (p === "all" || (p === "public" ? c.privacy === "public" : c.privacy && c.privacy !== "public"))
      && (!english.checked || !c.language || /^en/.test(c.language)))
      .sort((a, b) => (first.has(b.implementation) - first.has(a.implementation)));
    const shown = found.slice(0, 60);
    count.textContent = found.length > shown.length ? `Showing ${shown.length} of ${found.length}. Type to narrow it down.` : `${found.length} found`;
    const factsOf = (c) => [c.privacy ? (c.privacy === "public" ? "No account needed" : c.privacy === "private" ? "Needs an account" : "Partly needs an account") : "",
      c.protocol ? (c.protocol === "usenet" ? "Usenet" : "Torrent") : "", c.language && !/^en/.test(c.language) ? c.language : ""].filter(Boolean).join(" · ");
    list.replaceChildren(...shown.map((c) => el("li", {}, el("button", { type: "button", class: "option-card rx-pick", onclick: () => chosen(c) },
      // One state chip on the name's line; the facts (account, kind, language) in the small line (DASH-309, R3).
      el("span", { class: "rx-pick__name" }, el("strong", { text: c.name }),
        added.has(c.implementation) ? chip("Added already", "info", "check") : first.has(c.implementation) ? chip("Suggested", "info", "star") : null),
      factsOf(c) ? el("small", { class: "muted", text: factsOf(c) }) : null,
      el("small", { text: c.description || "" })))));
  };
  query.addEventListener("input", draw);
  privacy?.addEventListener("change", draw);
  english.addEventListener("change", draw);
  draw();
  setTimeout(() => query.focus(), 50);
  return sidePanel({ title: `Add ${words.a}`, wide: true, body: [el("div", { class: "stack-4" }, query, privacy, onlyEnglish, count, list)] });
}

// One state chip for a configured one: off, cannot start, resting after failures, failed last time, or working.
// The chip holds no time (DASH-309, R3): when it rests until is in the row's meta line (rxRestingUntil).
function rxRestingUntil(i) {
  const until = i.status?.disabled_until ? new Date(i.status.disabled_until) : null;
  return until && until > new Date() ? `Resting until ${formatWhen(until, "time")}` : "";
}
// A site that has failed this many searches in a row is not working, not just resting (a dead site can fail hundreds of times).
const RX_DEAD_AFTER = 5;
function rxDead(i) { return i.enabled && !i.error && (i.status?.failure_count || 0) >= RX_DEAD_AFTER; }
function rxState(i) {
  if (i.error) return chip("Cannot start", "danger");
  if (!i.enabled) return chip(...STATUS.inactive);
  if (rxDead(i)) return chip(...STATUS.notWorking);
  if (rxRestingUntil(i)) return chip("Resting", "warning");
  if (i.status?.failure_count) return chip("Failed last time", "warning");
  return chip(...STATUS.running);
}

function rxResults(i) {
  const s = i.stats;
  if (!s) return "";
  const parts = [`${s.queries ?? 0} ${s.queries === 1 ? "search" : "searches"}`, `${s.grabs ?? 0} chosen`];
  if (s.failures) parts.push(`${s.failures} failed`);
  if (s.avg_response_ms && s.queries) parts.push(`${(s.avg_response_ms / 1000).toFixed(1)} s each`);
  return parts.join(", ");
}

const SW_STATE = { passed: ["Passed", "success", "circle-check"], failed: ["Failed", "danger", "circle-alert"], "not-run": ["Not run", "muted", "clock"] };

function swChecks(rows) {
  return el("ul", { class: "check-list", "aria-label": "Test results" }, rows.map((r) => {
    const [word, tone, ic] = SW_STATE[r.state] || SW_STATE["not-run"];
    return el("li", { "data-state": r.state }, icon(ic), el("div", {}, el("strong", { text: r.title }), el("small", { text: r.detail })), el("span", { class: "chip", "data-tone": tone, text: word }));
  }));
}

const RX_WORDS = {
  indexers: { title: "Indexers (sites to search)", one: "indexer", a: "an indexer", many: "indexers", show: "show and change the indexers (sites to search) Reelix uses" },
  downloadclients: { title: "Download apps", one: "download app", a: "a download app", many: "download apps", show: "show and change Reelix's download apps" },
  mediaservers: { title: "Media servers", one: "media server", a: "a media server", many: "media servers", show: "show and change Reelix's media servers" },
  notifications: { title: "Notifications", one: "notification", a: "a notification", many: "notifications", show: "show and change Reelix's notifications" },
  importlists: { title: "Lists", one: "list", a: "a list", many: "lists", show: "show and change the lists Reelix follows" },
};

// One section for a kind: locked until the password is given, then the list with Add, Change, Test and Remove.
function rxKindSection(kind, description) {
  const words = RX_WORDS[kind];
  const body = el("div", { class: "stack-4" });
  let data = null;
  let search = null;

  const reopen = async (fn) => {
    try { await fn(); } catch (e) { body.prepend(notice("danger", "Reelix said no", e.message)); }
  };
  const open = async () => {
    body.replaceChildren(el("p", { class: "muted", text: "Asking Reelix…" }));
    try {
      const r = await rxCall(kind, "open", {}, words.show);
      if (!r) { locked(); return; }
      data = r;
      if (kind === "indexers") search = await rxCall("search", "open", {}, "show how Reelix searches");
      draw();
    } catch (e) { body.replaceChildren(notice("danger", "Reelix could not be asked", e.message), unlockButton()); }
  };
  const unlockButton = () => el("div", { class: "actions" },
    el("button", { type: "button", class: "btn", onclick: open }, icon("lock"), `Show ${words.title.toLowerCase()}`));
  const locked = () => body.replaceChildren(
    rxLockedNote(),
    unlockButton());

  const schemaFor = async (c) => {
    if (c.fields) return c;
    return rxCall(kind, "schema", { implementation: c.implementation }, `add ${c.name}`);
  };
  const add = (c) => reopen(async () => {
    const schema = await schemaFor(c);
    if (schema) rxEditPanel(kind, words, schema, null, (r) => { data = { ...data, ...r }; draw(); });
  });
  const change = (i) => reopen(async () => {
    const c = data.catalogue.find((x) => x.implementation === i.implementation) || { implementation: i.implementation, name: i.implementation_name };
    const schema = await schemaFor(c);
    if (schema) rxEditPanel(kind, words, schema, i, (r) => { data = { ...data, ...r }; draw(); }, (panel) => removeOne(i, panel));
  });
  const removeOne = (i, panel) => reopen(async () => {
    const yes = await confirmDialog({ title: `Remove ${i.name}?`, danger: true, confirm: "Remove",
      message: `Reelix stops using ${i.name} and forgets its settings. You can add it again later.` });
    if (!yes) return;
    const r = await rxCall(kind, "remove", { id: i.id }, `remove ${i.name}`);
    if (r) { panel?.close(); data = { ...data, ...r }; draw(); SharedComponents.savedHere(`rx-${kind}-saved`, `${i.name} removed`); }
  });

  const searchSettings = () => {
    if (!search) return null;
    const rows = [];
    if (search.vpn_available || search.through_vpn) {
      const vpn = el("input", { type: "checkbox", checked: search.through_vpn });
      vpn.addEventListener("change", () => reopen(async () => {
        const r = await rxCall("search", "vpn", { on: vpn.checked }, vpn.checked ? "send Reelix's searches through the VPN" : "stop sending Reelix's searches through the VPN");
        if (!r) { vpn.checked = !vpn.checked; return; }
        search = r; draw(); SharedComponents.savedHere();
      }));
      rows.push(switchRow("Search through the VPN", "Reelix's searches go out through Gluetun, as Prowlarr's did, so your internet provider can tell only that you use a VPN. If the VPN is down, searches wait rather than go out without it. Recommended.", vpn));
    } else {
      rows.push(el("p", { class: "small muted", text: "Reelix searches from this computer's own address. Add a VPN in Settings, Downloads, VPN to search through it." }));
    }
    const priv = el("input", { type: "checkbox", checked: search.allow_private });
    priv.addEventListener("change", () => reopen(async () => {
      const r = await rxCall("search", "private", { on: priv.checked }, "change which addresses Reelix may reach");
      if (!r) { priv.checked = !priv.checked; return; }
      search = r; draw(); SharedComponents.savedHere();
    }));
    rows.push(switchRow("Addresses on your network", "Lets Reelix reach a site at home, such as your own Jackett. Searching through the VPN needs it too. Otherwise, leave it turned off.", priv));
    return el("div", { class: "stack-2" }, el("h3", { text: "How Reelix searches" }), rows,
      search.flaresolverr ? el("p", { class: "small muted", text: `Sites with a browser check go through FlareSolverr at ${search.flaresolverr}.` }) : null);
  };


  const sayHere = (nodes) => { if (siteSays) siteSays.replaceChildren(...nodes); };
  let siteSays = null;
  const siteRow = (i) => {
    const s = i.site_state || { state: i.enabled ? "working" : "off", message: "", until: null };
    const at = s.until ? formatWhen(new Date(s.until), "time") : "";
    const [word, tone] = i.error ? ["Cannot start", "danger"] : s.state === "off" ? ["Turned off", "muted"] : s.state === "paused" ? [`Paused until ${at}`, "warning"]
      : s.state === "needs_attention" ? ["Needs your attention", "danger"] : ["Working", "success"];
    const line = s.state === "paused" ? `${s.message || "Reelix paused it after a failure."} Reelix tries again by itself at ${at}.`
      : s.state === "working" ? [i.name !== i.implementation_name ? i.implementation_name : "", rxResults(i) || "Not searched yet"].filter(Boolean).join(" · ") : s.message;
    const named = (b) => b.append(el("span", { class: "visually-hidden", text: ` ${i.name}` }));
    const btn = (text, ic, cls, fn) => { const b = el("button", { type: "button", class: `btn${cls ? ` ${cls}` : ""}` }, ic ? icon(ic) : null, text); named(b); b.addEventListener("click", fn); return b; };
    const test = btn("Test", "circle-check", "", () => reopen(async () => {
      sayHere([el("p", { class: "muted", text: `Testing ${i.name}…` })]);
      const r = await rxCall(kind, "wizard-test", { item: { id: i.id, implementation: i.implementation, name: i.name, enabled: i.enabled, priority: i.priority ?? 25, settings: i.settings || {} } }, `test ${i.name}`);
      sayHere(r ? [notice(r.ok ? "success" : "danger", r.ok ? `${i.name} passed its test` : `${i.name} did not pass its test`, r.ok ? "Reelix clears any pause when a test passes. Load the page again to update the list." : r.message), swChecks(r.checks)] : []);
      if (r) announce(r.ok ? `${i.name} passed its test` : `${i.name} did not pass its test`);
    }));
    const resetBtn = btn("Reset and retry", "rotate-ccw", "btn--primary", () => reopen(async () => {
      sayHere([el("p", { class: "muted", text: `Resetting ${i.name}…` })]);
      let r;
      try { r = await rxCall(kind, "reset", { id: i.id }, `reset ${i.name}`); }
      catch (e) { sayHere([notice("warning", "Reelix could not reset it", e.message)]); return; }
      if (!r) { sayHere([]); return; }
      data = { ...data, ...r };
      draw();
      siteSays = $("#rx-site-says");
      $(`[data-key="${i.id}"] .site-row__actions .btn`)?.focus();  // the list was drawn again: focus goes to the site's first action
      sayHere([notice("success", `${i.name} was reset`, "Reelix will search it again from now on. Select Test to check it.")]);
      announce(`${i.name} was reset`);
    }));
    const again = el("a", { class: "btn", href: `settings-add-site.html?edit=${i.id}` }, "Set up again");
    named(again);
    const edit = btn("Edit", "pencil", "btn--quiet", () => change(i));
    // A site that keeps failing can be turned off from here, as before (DASH-775).
    const off = rxDead(i) ? btn("Turn off", null, "btn--quiet", () => reopen(async () => {
      const r = await rxCall(kind, "save", { item: { id: i.id, implementation: i.implementation, name: i.name, enabled: false, priority: i.priority ?? 25, settings: i.settings || {} } }, `turn off ${i.name}`);
      if (r) { data = { ...data, ...r }; draw(); announce(`${i.name} turned off`); SharedComponents.savedHere(`rx-${kind}-saved`, `${i.name} turned off`); }
    })) : null;
    const actions = (s.state === "paused" || s.state === "needs_attention" ? [resetBtn, test, again, edit] : [test, again, edit]).concat(off ? [off] : []);
    return el("li", { class: "site-row", "data-key": String(i.id) },
      el("div", { class: "stack-2" }, el("h3", { class: "site-row__name" }, i.name, " ", chip(word, tone)), el("p", { class: "muted", text: line })),
      el("div", { class: "site-row__actions" }, ...actions));
  };

  const draw = () => {
    const items = data.items || [];
    // Settings pattern 8: each one a row with its state chip and Edit, which opens it in a slide-out (Test and
    // Remove are there); Add at the foot of the list.
    const rows = items.map((i) => {
      const edit = el("button", { type: "button", class: "btn btn--quiet btn--compact" }, icon("pencil"), "Edit",
        el("span", { class: "visually-hidden", text: ` ${i.name}` }));
      edit.addEventListener("click", () => change(i));
      const where = kind === "indexers" ? rxResults(i) || "Not searched yet" : i.settings?.url || i.settings?.host || i.settings?.base_url || "";
      const failures = i.status?.failure_count || 0;
      const why = i.error || (rxDead(i) ? `Failed ${failures.toLocaleString("en-GB")} times in a row${i.status?.last_failure_reason ? `: ${i.status.last_failure_reason}` : ""}` : i.status?.last_failure_reason) || "";
      const off = kind === "indexers" && rxDead(i) ? el("button", { type: "button", class: "btn btn--quiet btn--compact" }, "Turn off", el("span", { class: "visually-hidden", text: ` ${i.name}` })) : null;
      off?.addEventListener("click", () => reopen(async () => {
        const r = await rxCall(kind, "save", { item: { id: i.id, implementation: i.implementation, name: i.name, enabled: false, priority: i.priority ?? 25, settings: i.settings || {} } }, `turn off ${i.name}`);
        if (r) { data = { ...data, ...r }; draw(); announce(`${i.name} turned off`); SharedComponents.savedHere(`rx-${kind}-saved`, `${i.name} turned off`); }
      }));
      return el("li", { class: "row row--no-lead", "data-key": String(i.id) },
        el("div", {}, el("div", { class: "row__title", text: i.name }),
          el("div", { class: "row__meta", text: [i.name !== i.implementation_name ? i.implementation_name : "", where, i.enabled && !i.error ? rxRestingUntil(i) : "", why].filter(Boolean).join(" · ") })),
        el("div", { class: "row__side" }, rxState(i), off, edit));
    });
    // Sites to search (DASH-936): each site says Working, Paused until a time, or Needs your attention, with why in words.
    const table = kind === "indexers" && items.length ? el("ul", { class: "site-list", "aria-label": "Sites to search" }, items.map(siteRow))
      : items.length ? el("ul", { class: "rows", "aria-label": words.title }, rows)
      : emptyState(`No ${words.many} yet`, kind === "indexers" ? "Reelix cannot find anything to download until it has an indexer (a site to search)." : `Add ${words.a} when you need one.`);
    const buttons = el("div", { class: "actions" },
      kind === "indexers" ? el("a", { class: "btn btn--primary", href: "settings-add-site.html" }, icon("plus"), "Add a site step by step") : null,
      el("button", { type: "button", class: "btn", onclick: () => rxAddPanel(kind, words,
        kind === "indexers" ? data.catalogue.filter((c) => c.source === "definition") : data.catalogue, add,
        { have: data.items || [], suggested: data.suggested || [] }) }, icon("plus"), `Add ${words.a}`),
      kind === "indexers" ? el("button", { type: "button", class: "btn btn--quiet", onclick: () => rxAddPanel(kind, { ...words, a: "your own Torznab or Newznab address", many: "kinds" },
        data.catalogue.filter((c) => ["torznab", "newznab"].includes(c.implementation)), add) }, "Your own Torznab or Newznab address") : null,
      SharedComponents.savedSlot(`rx-${kind}-saved`));
    const known = data.definitions ? el("p", { class: "small muted", text: `Reelix knows ${data.definitions.loaded} sites${data.definitions.last_sync ? `, from a list it last updated on ${formatDate(data.definitions.last_sync)}` : ""}. Nothing is added unless you add it.` }) : null;
    const offers = kind === "mediaservers" || (kind === "importlists" && data.offers?.length) ? rxOffers(kind, data.offers || [], (r) => { data = { ...data, ...r }; draw(); }) : null;
    // DASH-257: a download app whose address or user differs from what Starboard set up, with Repair.
    const repair = kind === "downloadclients" && data.repair?.length ? notice("warning", "Reelix cannot reach some download apps the way Starboard set them up",
      `Repair puts back what Starboard set up for ${data.repair.join(", ")}, so you need no other password.`,
      el("button", { type: "button", class: "btn", onclick: (e) => reopen(async () => {
        e.currentTarget.disabled = true;
        const r = await rxCall("downloadclients", "repair", {}, "repair Reelix's download apps");
        if (r) { data = { ...data, ...r }; draw(); }
      }) }, "Repair")) : null;
    siteSays = kind === "indexers" ? el("div", { id: "rx-site-says", class: "stack-4", role: "status", "aria-live": "polite" }) : null;
    redraw(body, [repair, offers, siteSays, table, buttons, known, kind === "indexers" ? searchSettings() : null].filter(Boolean));
  };
  locked();
  rxAutoOpen(body, open);
  return section(`rx-${kind}`, words.title, description, body);
}

// Each media server (and the Plex watchlist): connected, ready to connect with the key Starboard has, or waiting for a key.
function rxOffers(kind, offers, done) {
  return el("ul", { class: "rx-picks", role: "list" }, offers.map((o) => {
    const action = o.connected ? null : o.has_key
      ? el("button", { type: "button", class: "btn", onclick: async (e) => {
        const btn = e.currentTarget;
        btn.disabled = true;
        try {
          const r = await rxCall(kind, "connect", { app: o.app }, `connect Reelix to ${o.name}`);
          if (r) { done(r); announce((r.done || []).join(". ")); }  // the row's chip shows it (DASH-309)
        } catch (err) { problem(err.message, btn); }
        finally { if (btn.isConnected) btn.disabled = false; }
      } }, o.words?.button || `Connect ${o.name}`)
      : el("a", { class: "btn btn--quiet", href: "/settings.html" }, o.words ? "Add Plex's token first" : `Add ${o.name}'s API key first`);
    return el("li", { class: "setting" },
      el("div", { class: "setting__text" }, el("span", { class: "setting__label", text: o.name }),
        el("span", { class: "setting__hint", text: o.words ? (o.connected ? o.words.connected : o.has_key ? o.words.ready : o.words.missing)
          : o.connected ? `Reelix tells ${o.name} about new files at once (${o.url}).`
          : o.has_key ? `Starboard has ${o.name}'s key, so it can connect them for you.` : `Starboard needs ${o.name}'s API key first.` })),
      el("div", { class: "setting__control" }, o.connected ? (o.error ? chip("Cannot start", "danger") : chip("Connected", "success")) : action));
  }));
}

// Called by startReelix in settings.js: the sections, after Version.
// Naming and background work (DASH-188, DASH-200): the folder and file names Reelix gives films and series, with an
// example of each that changes as you type, and how hard Reelix works in the background.
function rxLibrarySection() {
  const body = el("div", { class: "stack-4" });
  const labels = { movie_folder_format: ["Film folder", "movie_folder"], movie_file_format: ["Film file", "movie_file"],
    series_folder_format: ["Series folder", "series_folder"], season_folder_format: ["Season folder", "season_folder"],
    standard_episode_format: ["Episode file", "standard_episode"] };
  const open = async () => {
    body.replaceChildren(el("p", { class: "muted", text: "Asking Reelix…" }));
    try {
      const r = await rxCall("library", "open", {}, "show Reelix's naming");
      if (!r) { locked(); return; }
      draw(r);
    } catch (e) { body.replaceChildren(notice("danger", "Reelix could not be asked", e.message), unlock()); }
  };
  const unlock = () => el("div", { class: "actions" }, el("button", { type: "button", class: "btn", onclick: open }, icon("lock"), "Show naming and background work"));
  const locked = () => body.replaceChildren(rxLockedNote(), unlock());
  const draw = (r) => {
    const inputs = {};
    const examples = {};
    const rows = Object.entries(labels).map(([k, [label, ex]]) => {
      inputs[k] = el("input", { class: "input", value: r.naming[k] || "", spellcheck: "false", autocomplete: "off" });
      examples[k] = el("code", { class: "small", text: r.preview[ex] || "" });
      return el("div", { class: "stack-2" }, field(label, inputs[k]), el("p", { class: "small muted" }, "Example: ", examples[k]));
    });
    const errors = el("div");
    const pace = el("select", { class: "select" }, r.paces.map((p) => el("option", { value: p.value, text: p.label, selected: p.value === r.pace })));
    let timer = null;
    const typed = () => Object.fromEntries(Object.entries(inputs).map(([k, i]) => [k, i.value]));
    const refresh = () => {
      clearTimeout(timer);
      timer = setTimeout(async () => {
        try {
          const p = await rxCall("library", "preview", { naming: typed() }, "show an example");
          if (!p) return;
          for (const [k, [, ex]] of Object.entries(labels)) examples[k].textContent = p[ex] || "";
          errors.replaceChildren(p.errors?.length ? notice("warning", "Reelix cannot use this yet", p.errors.map((e) => e.message).join(". ")) : "");
        } catch (e) { errors.replaceChildren(notice("danger", "No example", e.message)); }
      }, 600);
    };
    Object.values(inputs).forEach((i) => i.addEventListener("input", refresh));
    const note = SharedComponents.savedSlot("rx-library-saved");
    const save = el("button", { type: "button", class: "btn btn--primary" }, "Save");
    save.addEventListener("click", async () => {
      save.disabled = true;
      try {
        const out = await rxCall("library", "save", { naming: typed(), pace: pace.value }, "change Reelix's naming");
        if (out) { draw(out); SharedComponents.savedHere("rx-library-saved"); }
      } catch (e) { errors.replaceChildren(notice("danger", "Not saved", e.message)); }
      finally { save.disabled = false; }
    });
    body.replaceChildren(
      el("p", { class: "small muted" }, "Words in braces are filled in by Reelix, such as ", el("code", { text: "{Movie Title}" }), " and ",
        el("code", { text: "{season}" }), ". Changes apply to files Reelix moves from now on."),
      ...rows, errors,
      field("Background work", pace, { hint: "How hard Reelix works on scans and refreshes. Light suits a small server: playing stays smooth. Changing How much it does in Settings, General, Performance does not change this." }),
      el("div", { class: "actions" }, save, note));
  };
  locked();
  rxAutoOpen(body, open);
  return section("rx-library", "Naming and background work", "The names Reelix gives film and series folders and files, and how hard it works in the background.", body);
}

// Radio (owner, 10 November 2026): point Reelix's radio at Audiobookshelf's Radio library, with the folder as
// Audiobookshelf reports it, and read it now, so Library, Radio can bring in the shows already on disk.
function rxRadioSection() {
  const body = el("div", { class: "stack-4" });
  const said = el("div", { "aria-live": "polite" });
  const go = el("button", { type: "button", class: "btn btn--primary" }, icon("link"), "Connect Audiobookshelf's Radio library");
  go.addEventListener("click", async () => {
    go.disabled = true;
    try { const out = await rxCall("radio", "connect", {}, "connect the radio library"); if (out) said.replaceChildren(notice("success", "Connected", out.done.join(". "))); }
    catch (e) { said.replaceChildren(notice("danger", "It did not connect", e.message)); }
    finally { go.disabled = false; }
  });
  api("/api/library/radio-import").then((s) => {
    if (s.connected) go.replaceChildren(icon("link"), "Connect again");
    onTitle(body.closest("section")?.querySelector("h2"), chip(s.connected ? "Connected" : "Not connected", s.connected ? "success" : "warning"));
    body.replaceChildren(
      el("p", { class: "small muted", text: s.connected
        ? `Reelix reads Audiobookshelf's Radio library. ${s.waiting ? `${s.waiting} ${s.waiting === 1 ? "show there is" : "shows there are"} not in your library yet: bring ${s.waiting === 1 ? "it" : "them"} in on Library, Radio.` : "Every show there is in your library."}`
        : "Reelix cannot find the radio shows you already have until it reads Audiobookshelf's Radio library." }),
      el("div", { class: "actions" }, go), said);
  }).catch((e) => body.replaceChildren(notice("info", "Reelix could not be asked", e.message)));
  return section("rx-radio", "Radio", "Where Reelix finds the radio shows you already have.", body);
}

// Picture quality (DASH-196, agreed by the owner on 10 November 2026). A: choose a level, HD recommended. B: what the
// level does, in words. C, under Advanced settings: change the level, with its qualities best first (Move up, Move
// down or drag; a tick for each), a Stop upgrading here line, extras as Prefer, Neutral or Never, and the largest file.
function rxQualitySection() {
  const body = el("div", { class: "stack-4" });
  const unlock = () => el("div", { class: "actions" }, el("button", { type: "button", class: "btn", onclick: open }, icon("lock"), "Show picture quality"));
  const locked = () => body.replaceChildren(rxLockedNote(), unlock());
  async function open() {
    body.replaceChildren(el("p", { class: "muted", text: "Asking Reelix…" }));
    try { const r = await rxCall("quality", "open", {}, "show picture quality"); if (!r) { locked(); return; } draw(r); }
    catch (e) { body.replaceChildren(notice("danger", "Reelix could not be asked", e.message), unlock()); }
  }
  const words = (list, none) => (list.length ? list.join(", ") : none);
  const summary = (lvl) => el("dl", { class: "facts", id: "rx-quality-words" },
    el("dt", { text: "Accepts" }), el("dd", { text: words(lvl.accepts, "Nothing ticked") }),
    el("dt", { text: "Stops upgrading at" }), el("dd", { text: lvl.upgrades ? (lvl.stops_at || "The best it accepts") : "Does not upgrade" }),
    el("dt", { text: "Prefers" }), el("dd", { text: words(lvl.prefers, "Nothing in particular") }),
    el("dt", { text: "Never takes" }), el("dd", { text: words(lvl.never, "Nothing is ruled out") }),
    el("dt", { text: "Upgrades" }), el("dd", { text: lvl.upgrades ? "Yes, when a better copy comes out" : "No, it keeps the first copy" }));
  const editor = (lvl, save) => {
    const name = (row) => row.label;
    const move = (label, dir) => el("button", { type: "button", class: "icon-btn", "data-move": dir, "aria-label": `Move ${label} ${dir}` }, icon(dir === "up" ? "arrow-up" : "arrow-down"));
    const ticks = {};
    const rowNode = (row) => {
      const tick = el("input", { type: "checkbox", checked: row.allowed, "aria-label": `Accept ${name(row)}` });
      ticks[row.key] = tick;
      return el("li", { class: row.allowed ? "sortable__row" : "sortable__row sortable__row--off", "data-value": row.key },
        el("span", { class: "sortable__handle", "aria-hidden": "true" }, icon("grip-vertical")),
        el("label", { class: "sortable__label check" }, tick, el("span", { class: "check__text", text: name(row) })),
        el("span", { class: "sortable__moves" }, move(name(row), "up"), move(name(row), "down")));
    };
    const stopRow = el("li", { class: "sortable__row sortable__row--marker", "data-value": "stop" },
      el("span", { class: "sortable__handle", "aria-hidden": "true" }, icon("grip-vertical")),
      el("span", { class: "sortable__label", text: "Stop upgrading here" }),
      el("span", { class: "sortable__moves" }, move("Stop upgrading here", "up"), move("Stop upgrading here", "down")));
    const list = el("ol", { class: "sortable", id: "rx-quality-order", "aria-label": `${lvl.title}: qualities, best first` });
    lvl.rows.forEach((row) => { if (row.key === lvl.stop) list.append(stopRow); list.append(rowNode(row)); });
    if (!list.contains(stopRow)) list.prepend(stopRow);
    Object.values(ticks).forEach((t) => t.addEventListener("change", () => t.closest(".sortable__row").classList.toggle("sortable__row--off", !t.checked)));
    const extras = lvl.extras.map((x) => el("div", { class: "rx-extra" }, el("span", { class: "rx-extra__name", "aria-hidden": "true", text: x.name }),
      segmentedFilter({ name: `rx-extra-${x.id}`, label: x.name, options: ["prefer", "neutral", "never"].map((c) => [c, c[0].toUpperCase() + c.slice(1)]), value: x.choice })));
    const upgrades = el("input", { type: "checkbox", id: "rx-quality-upgrades", checked: lvl.upgrades });
    const largest = el("input", { class: "input", id: "rx-quality-largest", inputmode: "decimal", value: lvl.largest_gb ?? "", autocomplete: "off" });
    const go = el("button", { type: "button", class: "btn btn--primary" }, `Save ${lvl.title}`);
    go.addEventListener("click", () => {
      setError(largest, "");
      const changes = {
        order: [...list.children].map((r) => r.dataset.value),
        allowed: Object.fromEntries(Object.entries(ticks).map(([k, t]) => [k, t.checked])),
        upgrades: upgrades.checked,
        extras: Object.fromEntries(lvl.extras.map((x) => [x.id, (body.querySelector(`input[name="rx-extra-${x.id}"]:checked`) || {}).value || "neutral"])),
        largest_gb: largest.value.trim(),
      };
      save(changes, go);
    });
    return el("div", { class: "stack-4", "data-advanced": "" },
      el("h3", { text: `Change ${lvl.title}` }),
      el("p", { class: "small muted", text: "Qualities best first. Tick the ones to accept. Reelix upgrades a film until it has a ticked quality under Stop upgrading here." }),
      list,
      el("label", { class: "check" }, upgrades, el("span", { class: "check__text", text: "Upgrade when a better copy comes out" })),
      lvl.extras.length ? el("div", { class: "stack-2" }, el("h4", { text: "Extras" }),
        el("p", { class: "small muted", text: "Prefer picks a release with it when there is a choice. Never refuses a release with it." }), ...extras) : null,
      field("Largest file", unitInput(largest, "GB"), { hint: "Leave it empty for no limit. Films over this size are not downloaded." }),
      el("div", { class: "actions" }, go));
  };
  const draw = (r) => {
    let shown = r.chosen;
    const render = () => {
      const lvl = r.levels.find((l) => l.id === shown) || r.levels[0];
      if (!lvl) { body.replaceChildren(notice("info", "Reelix has no picture quality levels", "Add one in Reelix itself, then come back.")); return; }
      const save = async (changes, control) => {
        control.disabled = true;
        try { const out = await rxCall("quality", "save", { id: lvl.id, changes }, `save ${lvl.title}`); if (out) { r = out; render(); SharedComponents.savedHere(); } }
        catch (e) { problem(e.message, control); }
        finally { control.disabled = false; }
      };
      const cards = el("div", { class: "option-cards option-cards--row", role: "radiogroup", "aria-label": "Level for new films and series" },
        r.levels.map((l) => {
          const pick = el("input", { type: "radio", name: "rx-level", value: String(l.id), checked: l.id === r.chosen });
          pick.addEventListener("change", async () => {
            try { const out = await rxCall("quality", "choose", { id: l.id }, "choose the level"); if (out) { r = out; shown = l.id; render(); SharedComponents.savedHere(); } }
            catch (e) { problem(e.message, pick); }
          });
          return el("label", { class: "option-card" }, pick, el("span", { class: "stack-1 rx-level" },
            l.recommended ? el("span", { class: "chip", "data-tone": "info", text: "Recommended" }) : null,
            el("strong", { text: l.title }), el("span", { class: "small muted", text: l.line || l.name })));
        }));
      body.replaceChildren(
        el("div", { class: "stack-2" }, el("h3", { text: "Choose a level" }),
          el("p", { class: "small muted", text: "For films and series added from now on. 4K needs about four times the space of HD." }), cards),
        el("div", { class: "stack-2" }, el("h3", { text: `What ${lvl.title} does` }), summary(lvl)),
        editor(lvl, save));
      SharedComponents.setupSortables(body);
      if (typeof applyAdvanced === "function") applyAdvanced();
    };
    render();
  };
  locked();
  rxAutoOpen(body, open);
  return section("rx-quality", "Picture quality", "How good films and series should be, and how far Reelix upgrades them.", body);
}

// The basics (DASH-226): films and series information, picture quality, language and who can ask, in the approved
// order. Each change saves at once; the TMDB key has its own Test and Save.
function rxBasicsSection() {
  const body = el("div", { class: "stack-4" });
  const unlock = () => el("div", { class: "actions" }, el("button", { type: "button", class: "btn", onclick: open }, icon("lock"), "Show the basic settings"));
  const locked = () => body.replaceChildren(rxLockedNote(), unlock());
  async function open() {
    body.replaceChildren(el("p", { class: "muted", text: "Asking Reelix…" }));
    try { const r = await rxCall("basics", "open", {}, "show Reelix's basic settings"); if (!r) { locked(); return; } draw(r); }
    catch (e) { body.replaceChildren(notice("danger", "Reelix could not be asked", e.message), unlock()); }
  }
  const save = async (changes, what, control) => {
    if (control) control.disabled = true;
    try { const r = await rxCall("basics", "save", { changes }, what); if (r) { draw(r); SharedComponents.savedHere(); } }
    catch (e) { problem(e.message, control); }
    finally { if (control) control.disabled = false; }
  };
  const draw = (r) => {
    const key = el("input", { class: "input", type: "password", autocomplete: "off", spellcheck: "false", id: "rx-tmdb" });
    const said = el("div", { "aria-live": "polite" });
    const test = el("button", { type: "button", class: "btn" }, "Test the key");
    test.addEventListener("click", async () => {
      try { const t = await rxCall("basics", "test-tmdb", { tmdb: key.value.trim() }, "test the key"); if (t) said.replaceChildren(notice("success", "It works", t.message)); }
      catch (e) { said.replaceChildren(notice("danger", "It did not work", e.message)); }
    });
    const keep = el("button", { type: "button", class: "btn btn--primary" }, "Save the key");
    keep.addEventListener("click", () => key.value.trim() ? save({ tmdb: key.value.trim() }, "save the TMDB key", keep) : setError(key, "Paste the key first"));
    const lang = el("select", { class: "select", id: "rx-language" }, r.languages.map((c) => el("option", { value: c.value, text: c.label, selected: c.value === r.language })));
    lang.addEventListener("change", () => save({ language: lang.value }, "change the language", lang));
    const who = el("select", { class: "select", id: "rx-who" }, r.whos.map((w) => el("option", { value: w.value, text: w.label, selected: w.value === r.who })));
    who.addEventListener("change", () => save({ who: who.value }, "change who can ask", who));
    body.replaceChildren(
      el("div", { class: "stack-2" }, titleChip(el("h3", { text: "Films and series information" }), chip(r.tmdb ? "Connected" : "No key yet", r.tmdb ? "success" : "warning")),
        el("p", { class: "small muted", text: "A free key from The Movie Database. Without it Reelix uses open data and matches fewer titles." }),
        field(r.tmdb ? "Change the key" : "TMDB key", key, { hint: "Paste the API Read Access Token or the API key from themoviedb.org, Settings, API." }),
        el("div", { class: "actions" }, keep, test), said),
      field("Language", lang, { hint: "Reelix skips releases in other languages, unless you choose any language." }),
      field("Who can ask", who, { hint: "For people who get a Reelix account from now on. Settings, Reelix, People changes those who have one." }));
  };
  locked();
  rxAutoOpen(body, open);
  return section("rx-basics", "Basic settings", "What Reelix searches for, and how good it should be.", body);
}

// A section that opens behind the Reelix password (the same pattern as the others), drawn by `draw(answer, body)`.
function rxLockedSection(id, title, about, kind, openBody, draw, what, openAction = "open", opener = null) {
  const body = el("div", { class: "stack-4" });
  const unlock = () => el("div", { class: "actions" }, el("button", { type: "button", class: "btn", onclick: open }, icon("lock"), `Show ${title.toLowerCase()}`));
  const locked = () => body.replaceChildren(rxLockedNote(), unlock());
  async function open() {
    body.replaceChildren(el("p", { class: "muted", text: "Asking Reelix…" }));
    try {
      const r = opener ? await opener() : await rxCall(kind, openAction, openBody, what);
      if (!r) { locked(); return; }
      draw(r, body);
      // The Show button went when Reelix was asked: focus moves to the first setting, not to the page itself (DASH-862)
      if (!document.activeElement || document.activeElement === document.body) body.querySelector("input:not([type=hidden]), select, textarea, button, a[href]")?.focus();
    }
    catch (e) { body.replaceChildren(notice("danger", "Reelix could not be asked", e.message), unlock()); }
  }
  locked();
  rxAutoOpen(body, open);
  return section(id, title, about, body);
}

// Information, Files, Requests, Books and Music (DASH-193, 195, 197): one schema each, drawn by the shared settings
// renderer (settings-schema.js, DASH-856) behind the Reelix password, which each request sends to sign in to Reelix.
// Subtitles (DASH-862) is the same, on its own route: one schema for Reelix's subtitles and, beside it, Bazarr's.
function rxFormSection(name, title, about, { app = "reelix", page = name, after = null } = {}) {
  const send = (action, body, what) => rxPost(settingsRoute(app, page, action), body, what);
  const draw = (form, body) => body.replaceChildren(form, ...(after ? [after()] : []));
  return rxLockedSection(`rx-${name}`, title, about, null, null, draw, `show ${title.toLowerCase()}`, null,
    () => schemaForm({ app, page, send, folderApp: "reelix", what: `change ${title.toLowerCase()}` }));
}

// Lingarr is a plug-in of its own (it translates subtitles); the Subtitles section only says where it is. Bazarr's
// tasks, such as searching for missing subtitles now, are on its own page (DASH-890).
function rxLingarrNote() {
  return el("div", { class: "stack-2" },
    el("p", { class: "small muted" }, "To search for missing subtitles now, or run another of Bazarr's tasks, open ",
      el("a", { href: "/settings-bazarr.html" }, "Bazarr tasks"), "."),
    el("p", { class: "small muted" }, "To turn a subtitle into another language, add the Lingarr plug-in in Plug-ins, ",
      el("a", { href: "/settings-plugins.html" }, "Manage"), "."));
}

// Folders (DASH-194): the library folders for each kind, as a list that opens (settings pattern 8). Edit opens the
// folder in a slide-out, with Take out; Add a folder at the foot chooses the kind and the location (pattern 4).
function rxFoldersSection() {
  const draw = (r, body) => {
    const editFolder = (f, opener) => {
      const out = el("button", { type: "button", class: "btn btn--danger" }, icon("trash-2"), "Take out of Reelix");
      const panel = sidePanel({ title: `${f.kind_name} folder`, opener, body: [
        el("dl", { class: "facts" }, el("dt", { text: "Folder inside Reelix" }), el("dd", { text: f.path }),
          el("dt", { text: "For" }), el("dd", { text: f.kind_name }),
          el("dt", { text: "Free" }), el("dd", { text: f.free != null ? formatBytes(f.free) : "Not known" })),
        f.ok ? null : notice("danger", "Reelix cannot reach it", "Check the folder is there and Reelix can write to it.")], foot: [out] });
      out.addEventListener("click", async () => {
        if (!await confirmDialog({ title: `Take ${f.path} out of Reelix?`, confirm: "Take out", danger: true,
          message: "Reelix stops using this folder for new files. The files in it stay on disk." })) return;
        try { const o = await rxCall("folders", "remove", { kind: f.kind, id: f.id }, "change Reelix's folders"); if (o) { panel.close(); draw(o, body); SharedComponents.savedHere("rx-folders-saved", o.done); } }
        catch (e) { problem(e.message, out); }
      });
    };
    const addFolder = (opener) => {
      const kind = el("select", { class: "select", id: "rx-folder-kind" }, r.kinds.map((k) => el("option", { value: k.value, text: k.label })));
      let picker = locationPicker({ id: "rx-folder-path", label: "Folder", app: "reelix", setting: kind.value });
      const holder = el("div", {}, picker.node);
      kind.addEventListener("change", () => {
        picker = locationPicker({ id: "rx-folder-path", label: "Folder", app: "reelix", setting: kind.value, value: picker.input.value });
        holder.replaceChildren(picker.node);
      });
      const add = el("button", { type: "button", class: "btn btn--primary" }, "Add the folder");
      const cancel = el("button", { type: "button", class: "btn", text: "Cancel" });
      const panel = sidePanel({ title: "Add a folder", opener, body: [el("div", { class: "form-stack" }, field("For", kind), holder,
        el("p", { class: "small muted", text: "Inside the media folder, such as /data/media/films-4k. Reelix makes it if it is not there." }))], foot: [add, cancel] });
      cancel.addEventListener("click", () => panel.close());
      setTimeout(() => kind.focus(), 0);  // a form in a slide-out starts in its first field
      add.addEventListener("click", async () => {
        try { const o = await rxCall("folders", "add", { kind: kind.value, path: picker.input.value.trim() }, "change Reelix's folders"); if (o) { panel.close(); draw(o, body); SharedComponents.savedHere("rx-folders-saved", o.done); } }
        catch (e) { setError(picker.input, e.message); picker.input.focus(); }
      });
    };
    const rows = r.folders.map((f) => {
      const edit = el("button", { type: "button", class: "btn btn--quiet btn--compact" }, "Edit", el("span", { class: "visually-hidden", text: ` ${f.path}` }));
      edit.addEventListener("click", () => editFolder(f, edit));
      return el("li", { class: "row row--no-lead" }, el("div", {}, el("div", { class: "row__title", text: f.path }),
        el("div", { class: "row__meta", text: [f.kind_name, f.free != null ? `${formatBytes(f.free)} free` : ""].filter(Boolean).join(" · ") })),
        el("div", { class: "row__side" }, chip(f.ok ? "Works" : "Cannot reach", f.ok ? "success" : "danger"), edit));
    });
    const add = el("button", { type: "button", class: "btn" }, icon("plus"), "Add a folder");
    add.addEventListener("click", () => addFolder(add));
    body.replaceChildren(rows.length ? el("ul", { class: "rows" }, rows)
      : emptyState("No folders yet", "Reelix has nowhere to put what it finds until it has one.", null),
      el("div", { class: "actions" }, add, SharedComponents.savedSlot("rx-folders-saved")));
  };
  return rxLockedSection("rx-folders", "Folders", "Where Reelix keeps each kind of media.", "folders", {}, draw, "show Reelix's folders");
}

// People (DASH-199): who has a Reelix account and what each may do.
function rxPeopleSection() {
  const draw = (r, body) => {
    body.replaceChildren(el("p", { class: "small", text: r.about }), el("ul", { class: "rows" }, r.people.map((p) => {
      const pick = el("select", { class: "select", "aria-label": `What ${p.name} may do` }, r.roles.map((o) => el("option", { value: o.value, text: o.label, selected: o.value === p.role })));
      pick.addEventListener("change", async () => {
        try { const out = await rxCall("people", "role", { id: p.id, role: pick.value }, "change what people may do"); if (out) { draw(out, body); SharedComponents.savedHere(); } }
        catch (e) { problem(e.message, pick); }
      });
      return el("li", { class: "row row--no-lead" }, el("div", {}, el("div", { class: "row__title", text: p.name }),
        el("div", { class: "row__meta", text: [p.user, p.from ? `signs in with ${p.from}` : ""].filter(Boolean).join(" · ") })), el("div", { class: "row__side" }, pick));
    })));
  };
  return rxLockedSection("rx-people", "People", "Who has a Reelix account, and what each may do.", "people", {}, draw, "show Reelix's people");
}

// YouTube and Spotify, in the full version only (DASH-216, DASH-126): on or off, the folder (inside /data, with the
// rest of the media), the tools Reelix needs, and Connect Spotify: open Spotify's page, agree, then paste the address
// it went to.
function rxDirectSection() {
  const draw = (r, body) => {
    // The switch and the folder apply at once (settings patterns 2 and 4).
    const on = el("input", { type: "checkbox", role: "switch", id: "rx-direct-on", "aria-labelledby": "rx-direct-on-l", checked: r.on });
    let saved = { on: r.on, folder: r.folder };
    const apply = async (control) => {
      const want = { on: on.checked, folder: folder.value.trim() };
      try {
        const o = await rxCall("direct", "save", want, "change YouTube and Spotify");
        if (o) { saved = want; SharedComponents.savedHere(); return; }
      } catch (e) { problem(e.message, control); }
      on.checked = saved.on; folder.value = saved.folder; where.refresh();
    };
    const where = locationPicker({ id: "rx-direct-folder", label: "Folder", app: "reelix", setting: "direct", value: r.folder,
      hint: "Inside /data: /data/downloads/direct, or /data/media/music to put music straight into the library.", onChange: () => apply(folder) });
    const folder = where.input;
    on.addEventListener("change", () => apply(on));
    const sp = r.spotify;
    const address = el("input", { class: "input", id: "rx-spotify-back", autocomplete: "off", spellcheck: "false", placeholder: "https://" });
    const connect = el("button", { type: "button", class: "btn" }, sp.connected ? "Connect again" : "Connect Spotify");
    const finish = el("button", { type: "button", class: "btn btn--primary" }, "Finish connecting");
    const step2 = el("div", { class: "form-stack", hidden: true }, field("The address Spotify went to", address,
      { hint: "After you agree in Spotify, the page may not open. Copy its whole address from the address bar and paste it here." }), el("div", { class: "actions" }, finish));
    connect.addEventListener("click", async () => {
      try { const o = await rxCall("direct", "spotify-start", {}, "connect Spotify"); if (o?.url) { window.open(o.url, "_blank", "noopener"); step2.hidden = false; address.focus(); } }
      catch (e) { problem(e.message, connect); }
    });
    finish.addEventListener("click", async () => {
      try { const o = await rxCall("direct", "spotify-finish", { address: address.value.trim() }, "connect Spotify"); if (o) { draw(o, body); announce(o.done); } }
      catch (e) { setError(address, e.message); address.focus(); }
    });
    const off = sp.connected ? el("button", { type: "button", class: "btn btn--quiet" }, "Disconnect Spotify") : null;
    off?.addEventListener("click", async () => { if (!await confirmDialog({ title: "Disconnect Spotify?", confirm: "Disconnect", danger: true,
      message: "Spotify links stop working until you connect again. Nothing you downloaded is removed." })) return; try { const o = await rxCall("direct", "spotify-off", {}, "disconnect Spotify"); if (o) { draw(o, body); announce(o.done); } } catch (e) { problem(e.message, off); } });
    body.replaceChildren(
      r.folder_warning ? notice("warning", "Downloads go to the wrong place", r.folder_warning) : null,
      el("ul", { class: "settings-rows" }, settingRow("YouTube and Spotify downloads", "Paste a link on Downloads, From a link.", el("label", { class: "switch" }, on), "rx-direct-on-l")),
      where.node,
      el("p", { class: "small", text: `Tools: ${r.tools.map((t) => `${t.tool} ${t.ok ? "ready" : "missing"}`).join(", ") || "not reported"}.` }),
      titleChip(el("h3", { text: "Spotify" }), chip(sp.connected ? `Connected${sp.user ? ` as ${sp.user}` : ""}` : sp.waiting ? "Waiting for you to finish" : "Not connected", sp.connected ? "success" : "muted")),
      sp.problem ? el("p", { class: "small", text: sp.problem }) : null,
      el("div", { class: "actions" }, connect, off), step2);
  };
  return rxLockedSection("rx-direct", "YouTube and Spotify", "Downloads from a YouTube or Spotify link, in the full version of Reelix.", "direct", {}, draw, "show YouTube and Spotify");
}

// Tags, path mappings and the site list (DASH-204): Reelix's smaller settings. Each opens behind the Reelix password,
// as the other sections do. Tags and path mappings are lists that open (settings pattern 8): each row has Edit, which
// opens a slide-out with Remove; Add at the foot. The site list's choices apply at once (pattern 2).
function rxTagsSection() {
  const draw = (r, body) => {
    const after = (o, note) => { draw(o, body); SharedComponents.savedHere("rx-tags-saved", note || o.done); };
    const editTag = (t, opener) => {
      const remove = el("button", { type: "button", class: "btn btn--danger" }, icon("trash-2"), "Remove");
      const panel = sidePanel({ title: `Tag ${t.label}`, opener, body: [
        el("p", { text: "Reelix uses tags to pair sites, download apps, lists and notifications with the films, series and shows that carry the same tag." }),
        el("p", { class: "small muted", text: "Reelix cannot rename a tag. To change its name, add the new one, tag things with it, then remove this one." })],
        foot: [remove] });
      remove.addEventListener("click", async () => {
        if (!await confirmDialog({ title: `Remove the tag ${t.label}?`, confirm: "Remove", danger: true,
          message: "Reelix takes it off every site, download app, list and item that has it. Nothing else changes." })) return;
        try { const o = await rxCall("extras", "tag-remove", { id: t.id }, "change Reelix's tags"); if (o) { panel.close(); after(o); } }
        catch (e) { problem(e.message, remove); }
      });
    };
    const addTag = (opener) => {
      const label = el("input", { class: "input", id: "rx-tag-label", autocomplete: "off", spellcheck: "false", maxlength: "40" });
      const save = el("button", { type: "button", class: "btn btn--primary" }, "Save");
      const cancel = el("button", { type: "button", class: "btn", text: "Cancel" });
      const panel = sidePanel({ title: "Add a tag", opener, body: [el("form", { class: "form-stack", novalidate: true, onsubmit: (e) => { e.preventDefault(); save.click(); } },
        field("Name", label, { required: true, hint: "Such as 4k, kids or flaresolverr. Letters, numbers, spaces, dots and dashes." }))], foot: [save, cancel] });
      cancel.addEventListener("click", () => panel.close());
      setTimeout(() => label.focus(), 0);
      save.addEventListener("click", async () => {
        if (!label.value.trim()) { setError(label, "Give the tag a name"); label.focus(); return; }
        setError(label, "");
        save.disabled = true;
        try { const o = await rxCall("extras", "tag-add", { label: label.value }, "add a tag"); if (o) { panel.close(); after(o); } }
        catch (e) { setError(label, e.message); label.focus(); }
        finally { if (save.isConnected) save.disabled = false; }
      });
    };
    const rows = r.tags.map((t) => {
      const edit = el("button", { type: "button", class: "btn btn--quiet btn--compact" }, icon("pencil"), "Edit", el("span", { class: "visually-hidden", text: ` ${t.label}` }));
      edit.addEventListener("click", () => editTag(t, edit));
      return el("li", { class: "row row--no-lead", "data-key": `tag-${t.id}` }, el("div", {}, el("div", { class: "row__title", text: t.label })),
        el("div", { class: "row__side" }, edit));
    });
    const add = el("button", { type: "button", class: "btn" }, icon("plus"), "Add a tag");
    add.addEventListener("click", () => addTag(add));
    redraw(body, [rows.length ? el("ul", { class: "rows", "aria-label": "Tags" }, rows)
      : emptyState("No tags yet", "You need one only to keep some sites or download apps for some things, such as 4K films."),
      el("div", { class: "actions" }, add, SharedComponents.savedSlot("rx-tags-saved"))]);
  };
  return rxLockedSection("rx-tags", "Tags", "Labels that pair sites and download apps with the things they are for.", "extras", {}, draw, "show Reelix's tags", "tags");
}

function rxMappingsSection() {
  const draw = (r, body) => {
    const after = (o) => { draw(o, body); SharedComponents.savedHere("rx-mappings-saved", o.done); };
    const editMapping = (m, opener) => {
      const editing = !!m;
      const hostList = [...new Set([...(r.hosts || []), m?.host].filter(Boolean))];
      const host = el("input", { class: "input", id: "rx-map-host", autocomplete: "off", spellcheck: "false", value: m?.host || hostList[0] || "", list: "rx-map-hosts" });
      const hosts = el("datalist", { id: "rx-map-hosts" }, hostList.map((h) => el("option", { value: h })));
      const remote = el("input", { class: "input", id: "rx-map-remote", autocomplete: "off", spellcheck: "false", value: m?.remote || "", placeholder: "/downloads/" });
      const local = locationPicker({ id: "rx-map-local", label: "The same folder, inside Reelix", app: "reelix", value: m?.local || "",
        hint: "Browse to the folder Reelix can read the finished downloads in." });
      const save = el("button", { type: "button", class: "btn btn--primary" }, "Save");
      const status = el("div", { "aria-live": "polite" });
      const foot = [save];
      const panel = sidePanel({ title: editing ? `Path mapping for ${m.host}` : "Add a path mapping", opener, wide: true, body: [
        el("p", { class: "small", text: "Only needed when a download app reports a folder that Reelix knows by another name, such as an app on another computer. Apps Starboard set up share one folder and need none." }),
        el("div", { class: "form-stack" },
          field("Download app's host", el("span", {}, host, hosts), { required: true, hint: "As in Reelix's Download apps, such as gluetun or 192.168.1.20." }),
          field("The folder the download app reports", remote, { required: true, hint: "As the download app shows it, such as /downloads/ or D:\\Downloads\\." }),
          local.node), status], foot });
      if (editing) {
        const remove = el("button", { type: "button", class: "btn btn--danger" }, icon("trash-2"), "Remove");
        remove.addEventListener("click", async () => {
          if (!await confirmDialog({ title: `Remove the path mapping for ${m.host}?`, confirm: "Remove", danger: true,
            message: `Reelix finds ${m.host}'s finished downloads where the app says they are. Nothing on disk changes.` })) return;
          try { const o = await rxCall("extras", "mapping-remove", { id: m.id }, "change Reelix's path mappings"); if (o) { panel.close(); after(o); } }
          catch (e) { problem(e.message, remove); }
        });
        panel.setFoot([save, remove]);
      } else {
        const cancel = el("button", { type: "button", class: "btn", text: "Cancel" });
        cancel.addEventListener("click", () => panel.close());
        panel.setFoot([save, cancel]);
      }
      setTimeout(() => host.focus(), 0);
      save.addEventListener("click", async () => {
        for (const [input, words] of [[host, "Give the download app's host"], [remote, "Give the folder the download app reports"]]) setError(input, input.value.trim() ? "" : words);
        const empty = [host, remote].find((i) => !i.value.trim());
        if (empty) { empty.focus(); return; }
        if (!local.input.value.trim()) { setError(local.input, "Choose the folder inside Reelix"); local.input.focus(); return; }
        save.disabled = true;
        status.replaceChildren();
        try {
          const o = await rxCall("extras", "mapping-save", { id: m?.id, host: host.value.trim(), remote: remote.value.trim(), local: local.input.value.trim() }, "change Reelix's path mappings");
          if (o) { panel.close(); after(o); }
        } catch (e) { status.replaceChildren(notice("danger", "Not saved", e.message)); }
        finally { if (save.isConnected) save.disabled = false; }
      });
    };
    const rows = r.mappings.map((m) => {
      const edit = el("button", { type: "button", class: "btn btn--quiet btn--compact" }, icon("pencil"), "Edit", el("span", { class: "visually-hidden", text: ` the mapping for ${m.host}` }));
      edit.addEventListener("click", () => editMapping(m, edit));
      return el("li", { class: "row row--no-lead", "data-key": `map-${m.id}` }, el("div", {}, el("div", { class: "row__title", text: m.host }),
        el("div", { class: "row__meta", text: `${m.remote} is ${m.local} for Reelix` })), el("div", { class: "row__side" }, edit));
    });
    const add = el("button", { type: "button", class: "btn" }, icon("plus"), "Add a path mapping");
    add.addEventListener("click", () => editMapping(null, add));
    redraw(body, [rows.length ? el("ul", { class: "rows", "aria-label": "Path mappings" }, rows)
      : emptyState("No path mappings", "Reelix finds finished downloads where each download app says they are. That is right for apps Starboard set up."),
      el("div", { class: "actions" }, add, SharedComponents.savedSlot("rx-mappings-saved"))]);
  };
  return rxLockedSection("rx-mappings", "Path mappings", "When a download app and Reelix name the same folder differently.", "extras", {}, draw, "show Reelix's path mappings", "mappings");
}

const RX_LIST_STATE = { ok: STATUS.upToDate, updating: STATUS.updating, failed: STATUS.failed, never: STATUS.neverUpdated };
function rxSiteListSection() {
  const draw = (r, body) => {
    const sectionNode = body.closest("section");
    const [words, tone] = RX_LIST_STATE[r.state] || RX_LIST_STATE.ok;
    if (sectionNode) onTitle(sectionNode.querySelector("h2"), chip(words, tone));
    const now = async (changes, control, undo) => {
      try { const o = await rxCall("extras", "site-list-save", { on: on.checked, every: every.value, ...changes }, "change how the site list updates"); if (o) { draw(o, body); SharedComponents.savedHere(); return; } }
      catch (e) { problem(e.message, control); }
      undo();
    };
    const on = el("input", { type: "checkbox", role: "switch", id: "rx-list-on", "aria-labelledby": "rx-list-on-l", checked: r.on });
    on.addEventListener("change", () => now({}, on, () => { on.checked = !on.checked; }));
    const every = el("select", { class: "select", id: "rx-list-every", "aria-labelledby": "rx-list-every-l", disabled: !r.on },
      r.choices.map((c) => el("option", { value: String(c.value), text: c.label, selected: c.value === r.every })));
    const was = every.value;
    every.addEventListener("change", () => now({}, every, () => { every.value = was; }));
    const update = el("button", { type: "button", class: "btn", disabled: r.syncing }, icon("refresh-cw"), "Update now");
    update.addEventListener("click", async () => {
      update.disabled = true;
      try {
        const o = await rxCall("extras", "site-list-sync", {}, "update the site list");
        if (o) { draw(o, body); $("[data-check-again]", body)?.focus(); announce(o.done); } else update.disabled = false;
      }
      catch (e) { update.disabled = false; problem(e.message, update); }
    });
    // No polling (lightweight): while Reelix updates, Check now asks once.
    const again = r.syncing ? SharedComponents.checkNow({ className: "btn btn--quiet" }) : null;
    if (again) again.dataset.checkAgain = "true";
    again?.addEventListener("click", async () => {
      try {
        const o = await rxCall("extras", "site-list", {}, "show the site list");
        if (o) { draw(o, body); ($("[data-check-again]", body) || $("button", body))?.focus(); announce(RX_LIST_STATE[o.state]?.[0] || ""); }
      }
      catch (e) { problem(e.message, again); }
    });
    const facts = el("dl", { class: "facts" },
      el("dt", { text: "Sites Reelix knows" }), el("dd", { text: r.loaded != null ? Number(r.loaded).toLocaleString("en-GB") : "Not known" }),
      el("dt", { text: "Last updated" }), el("dd", { text: r.last_sync ? formatDate(r.last_sync, true) : "Never" }),
      el("dt", { text: "Last checked" }), el("dd", { text: r.last_check ? formatDate(r.last_check, true) : "Never" }),
      r.custom ? el("dt", { text: "Your own site files" }) : null, r.custom ? el("dd", { text: String(r.custom) }) : null);
    const failed = r.failed_count ? el("details", { class: "disclosure" }, el("summary", { text: `${r.failed_count} ${r.failed_count === 1 ? "site file" : "site files"} Reelix could not read` }),
      el("div", { class: "disclosure__body" }, el("ul", { class: "small" }, r.failed.map((f) => el("li", { text: `${f.id}: ${f.error}` }))))) : null;
    body.replaceChildren(...[
      r.state === "failed" ? notice("danger", "The last update failed", `${r.error} Reelix keeps the list it has. Try Update now later.`) : null,
      r.syncing ? notice("info", "Reelix is updating the site list", "It takes a minute or so. Select Check now to find out how it went.", again) : null,
      el("ul", { class: "settings-rows" },
        settingRow("Update the site list automatically", "Reelix fetches the newest list of sites and how to search each one. Your sites and their settings stay as they are. Recommended.", el("label", { class: "switch" }, on), "rx-list-on-l"),
        settingRow("How often", "", every, "rx-list-every-l")),
      facts, failed, el("div", { class: "actions" }, update)].filter(Boolean));
  };
  return rxLockedSection("rx-sitelist", "Site list updates", "The list of sites Reelix can search, and how it keeps it up to date.", "extras", {}, draw, "show the site list", "site-list");
}

// Each of Reelix's settings by the name a page gives it in data-reelix-sections (DASH-779), and the page it lives on.
const RX_SECTIONS = {
  indexers: () => rxKindSection("indexers", "The indexers (sites to search) Reelix uses to find films, series, books and music, for torrent and Usenet. Nothing is added unless you add it."),
  sitelist: () => rxSiteListSection(),
  downloadclients: () => rxKindSection("downloadclients", "The apps that download what Reelix chooses."),
  mappings: () => rxMappingsSection(),
  direct: () => (rxAbout?.edition === "full" ? rxDirectSection() : null),
  basics: () => rxBasicsSection(),
  quality: () => rxQualitySection(),
  information: () => rxFormSection("information", "Information", "Where Reelix finds details about films and series."),
  folders: () => rxFoldersSection(),
  mediaservers: () => rxKindSection("mediaservers", "Reelix tells Jellyfin and Audiobookshelf about each new file, so it shows in them at once."),
  importlists: () => rxKindSection("importlists", "Lists Reelix follows, such as a Trakt or IMDb list, to add what is on them."),
  radio: () => rxRadioSection(),
  requests: () => rxFormSection("requests", "Requests", "What happens when someone asks for something."),
  people: () => rxPeopleSection(),
  notifications: () => rxKindSection("notifications", "Where Reelix tells you what it did: Discord, email, ntfy and others."),
  library: () => rxLibrarySection(),
  files: () => rxFormSection("files", "Files", "How Reelix moves finished downloads into your library."),
  subtitles: () => rxFormSection("subtitles", "Subtitles", "Which subtitles Reelix and Bazarr fetch, in which languages, and from where.",
    { app: "subtitles", page: "settings", after: rxLingarrNote }),
  tags: () => rxTagsSection(),
  books: () => rxFormSection("books", "Books", "How Reelix handles books and audiobooks."),
  music: () => rxFormSection("music", "Music", "How Reelix handles albums."),
};

// Reelix's settings named by `names`, once Starboard knows where Reelix is.
function reelixSections(names) {
  const holder = el("div", { class: "rx-admin stack-6" });
  api("/api/reelix/admin/about").then((a) => {
    rxAbout = a;
    if (a.held) rxHold(rxHeld.user);
    if (!a.address) {
      holder.replaceChildren(section("rx-admin", "Reelix's settings", "Reelix's own settings show here once it is on your dashboard.",
        notice("info", "Reelix is not on your dashboard", "Add it in Your apps, or install it with Install apps.",
          el("a", { class: "btn", href: "/settings.html" }, "Your apps"))));
      return;
    }
    // Each section answers to #rx-<name>, so a link from the registry, search or an older address finds it
    const made = names.map((n) => { const node = RX_SECTIONS[n]?.(); if (node && !node.id) node.id = `rx-${n}`; return node; });
    holder.replaceChildren(...made.filter(Boolean));  // replaceChildren writes a null as the word "null"
    if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
  }).catch((e) => holder.replaceChildren(notice("danger", "Could not read Reelix's settings", e.message)));
  return holder;
}

// A page names the Reelix settings it shows: <div data-reelix-sections="indexers sitelist"></div>.
document.addEventListener("DOMContentLoaded", () => {
  for (const spot of document.querySelectorAll("[data-reelix-sections]")) {
    spot.replaceChildren(reelixSections(spot.dataset.reelixSections.split(/\s+/).filter(Boolean)));
    spot.removeAttribute("aria-busy");
  }
});
