// One way to draw a settings page from its schema (DASH-856, issue 584). schemaForm({ app, page }) asks Starboard's one
// route, POST /api/settings/<app>/<page>/open, and draws the answer with the design system's settingsForm (part
// settings-form), which applies the settings rules (design system DESIGN-SYSTEM.md 9.1): a group of choices saves
// each change at once, a group with entered text saves with Save changes, a secret saves on its own. Saving and Test
// go through the same route; the server checks every value against the same schema (starboard/settings_schema.py).
//
// The gate is the server's: a field gated "password" (every secret and address, and anything risky) asks for
// Starboard's password in a dialog before the change goes, and a field with confirm words says them first, with the
// outcome on the button and focus on Cancel. An "app-admin" page (Reelix) passes send, which signs in to the app.
//   schemaForm({ app, page, heading = 3, send, folderApp, what, onSaved(answer), id })  id: each group is the section <id>-<group> -> Promise of the section (or throws an Error)
//   send(action, body, what): resolves the answer or null when the person cancelled; default: Starboard's own route.

const settingsRoute = (app, page, action) => `/api/settings/${encodeURIComponent(app)}/${encodeURIComponent(page)}/${action}`;

// The design system's folder field gets Starboard's folder browser: the path as the app sees it (locations.py).
function schemaBrowse(folderApp) {
  return () => new Promise((resolve) => {
    const opener = document.activeElement;
    folderBrowser("", opener, async (host) => {
      try { resolve((await api(`/api/locations/chosen?app=${encodeURIComponent(folderApp)}&host=${encodeURIComponent(host)}`)).path); }
      catch (e) { problem(e.message, opener); resolve(null); }
    });
  });
}

async function schemaForm({ app, page, heading = 3, send = null, folderApp = "host", what = "", onSaved = null, id = "" }) {
  const go = send || ((action, body) => api(settingsRoute(app, page, action), { method: "POST", body }));
  const words = what || `change ${page}`;
  const view = await go("open", {}, `show ${words.replace(/^change /, "")}`);
  if (!view) return null;
  const fieldsOf = Object.fromEntries(view.schema.groups.flatMap((g) => g.fields.map((f) => [f.key, f])));
  let held = { password: null, confirmed: false };  // for the one save the gate let through

  // Confirm words first (focus on Cancel, the outcome on the button), then Starboard's password (9.1, rules 9 and 10).
  async function gate(kind, { keys }) {
    held = { password: null, confirmed: false };
    const asks = keys.map((k) => fieldsOf[k]?.confirm).filter(Boolean);
    for (const c of asks) {
      if (!(await confirmDialog({ title: c.button, message: c.message, confirm: c.button, careful: true }))) return false;
      held.confirmed = true;
    }
    if (kind !== "password") return true;  // app-admin: send signs in to the app itself
    const pw = passwordInput(`sf-password-${view.schema.id.replace(/\W/g, "-")}`);
    const label = keys.map((k) => fieldsOf[k]?.label).filter(Boolean).join(", ");
    const ok = await confirmDialog({ title: NEED_PASSWORD, confirm: "Continue",
      message: `${label || "This setting"} needs your password again. Starboard checks it and keeps nothing.`, fields: [passwordField(pw)] });
    if (!ok || !pw.value) return false;
    held.password = pw.value;
    return true;
  }

  // The answer settingsForm expects: { ok, errors: [{ key, message }], message, restart_needed }.
  async function save(values) {
    const body = { values, ...(held.password ? { password: held.password } : {}), ...(held.confirmed ? { confirmed: true } : {}) };
    held = { password: null, confirmed: false };
    try {
      const out = await go("save", body, words);
      if (!out) return { ok: false, message: "Not saved: the password was not given" };
      if (onSaved) onSaved(out);
      return { ok: true, restart_needed: out.restart_needed };
    } catch (e) {
      return { ok: false, errors: e.data?.errors, message: e.message };
    }
  }

  async function test({ key, values }) {
    try { const r = await go("test", { values }, `test ${words.replace(/^change /, "")}`); return r || { ok: false, message: "Not tested" }; }
    catch (e) { return { ok: false, message: e.message, key: e.data?.errors?.[0]?.key || key }; }
  }

  const form = SharedComponents.settingsForm({ schema: view.schema, values: view.values, save, gate, heading, id,
    test: view.schema.groups.some((g) => g.test || g.fields.some((f) => f.test)) ? test : null,
    browse: view.schema.groups.some((g) => g.fields.some((f) => f.kind === "folder")) ? schemaBrowse(folderApp) : null });
  if (id) form.id = `${id}-${page}-form`;  // two pages with one prefix (Jellyfin's) keep one id each
  return form;
}
