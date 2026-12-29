// Add a site, step by step (DASH-936, DASH-934; owner, 29 December 2026). Choose the site, say whether you have an account,
// copy your cookie (the guide is built from the site's own definition, so every cookie site has one), test the site with
// three plain-word checks, pick categories, check your answers. The site is saved only after a passing test, so a site
// can never be paused by its own empty set-up. Usenet and Torznab sites have the same shape without the account and
// cookie steps. Uses wizardFrame, field, notice and rxSchemaForm from settings-core.js and reelix-settings.js, which load first.

const SW_LOGIN = { public: "Public: no account needed", account: "Private: you sign in with your user name and password",
  cookie: "Private: you sign in with a cookie from your browser", address: "Usenet or Torznab: an address and a key" };
const SW_BROWSERS = {
  chrome: { name: "Google Chrome", how: ["Press F12 to open the developer tools, then choose Application at the top.", "Under Storage, open Cookies, then choose the site's address."] },
  edge: { name: "Microsoft Edge", how: ["Press F12 to open the developer tools, then choose Application at the top.", "Under Storage, open Cookies, then choose the site's address."] },
  firefox: { name: "Firefox", how: ["Press F12 to open the developer tools, then choose Storage at the top.", "Open Cookies, then choose the site's address."] },
  safari: { name: "Safari", how: ["Turn on Show features for web developers in Safari's settings. Then press Option, Command and I.", "Choose Storage, open Cookies, then choose the site's address."] },
};

// The cookie guide, numbered, for the chosen browser and the chosen site.
function swCookieSteps(site, browser) {
  const c = site.cookie || {};
  const names = c.names || [];
  const url = c.site_url || site.info_url || "";
  const open = url ? el("li", {}, "Open ", el("a", { href: url, target: "_blank", rel: "noopener noreferrer", text: `${site.name} (opens in a new tab)` }), " and sign in if it asks.")
    : el("li", { text: `Open ${site.name} in a new tab and sign in if it asks.` });
  const which = names.length ? el("li", {}, `Find the cookies named ${names.join(" and ")}. Copy the Value of each.`)
    : el("li", { text: "Copy the Value of every cookie the site set. Reelix sends them all." });
  const paste = el("li", {}, "Paste them in the box on this page", names.length ? ` in this form: ${names.map((n) => `${n}=VALUE`).join("; ")}` : ", with a semicolon between them", ".");
  return el("ol", { class: "wizard__list" }, open, ...SW_BROWSERS[browser].how.map((t) => el("li", { text: t })), which, paste);
}

async function startSiteWizard() {
  const root = $("#site-wizard");
  root.removeAttribute("aria-busy");
  root.replaceChildren(SharedComponents.wait("Loading the sites Reelix knows"));
  let data;
  try { data = await rxCall("indexers", "open", {}, "show the sites Reelix knows"); }
  catch (e) { root.replaceChildren(notice("danger", "Reelix said no", e.message)); return; }
  if (!data) { root.replaceChildren(notice("info", "Reelix needs its password first", "Choose Add a site again to enter it.")); return; }
  const sites = (data.catalogue || []).filter((c) => c.source === "definition" || c.login === "address" || !c.source);
  const have = new Set((data.items || []).map((i) => i.implementation));
  const S = { site: null, schema: null, account: "yes", browser: /Firefox/.test(navigator.userAgent) ? "firefox" : "chrome", cookie: "", form: null,
    values: {}, categories: null, test: null, tested: "", query: "", editId: null };
  const fieldsOf = () => (S.schema?.fields || []).filter((f) => f.name !== "cookie");
  const detailFields = () => fieldsOf().filter((f) => !f.advanced && f.required && f.type !== "bool" && !(f.default && f.default !== ""));
  const categoryField = () => fieldsOf().find((f) => f.type === "multi_select" && /categor/i.test(`${f.name} ${f.label}`));
  const stepsNow = () => {
    const list = S.editId ? [] : [{ id: "site", title: "Choose the site", question: "Which site do you want to search?", skippable: false }];
    if (!S.site) return list;
    if (S.site.login === "cookie" || S.site.login === "account") list.push({ id: "account", title: "Your account", question: `Do you have an account at ${S.site.name}?`, skippable: false });
    if (S.site.login === "cookie") list.push({ id: "cookie", title: "Copy your cookie", question: `Copy your ${S.site.name} cookie`, skippable: false });
    if (S.site.login !== "cookie" && S.schema && detailFields().length) list.push({ id: "details", title: S.site.login === "address" ? "Address" : "Sign in", question: S.site.login === "address" ? `Where is ${S.site.name}?` : `Sign in to ${S.site.name}`, skippable: false });
    list.push({ id: "test", title: "Test the site", question: `Testing ${S.site.name}`, skippable: false });
    if (S.schema && categoryField()) list.push({ id: "categories", title: "Categories", question: "Which categories should Reelix search?", skippable: true });
    list.push({ id: "check", title: "Check your answers", question: "Check your answers", skippable: false });
    return list;
  };
  const item = () => {
    const settings = { ...S.values };
    if (S.site.login === "cookie") settings.cookie = S.cookie;
    if (S.categories) settings[categoryField().name] = S.categories;
    return { ...(S.editId ? { id: Number(S.editId) } : {}), implementation: S.site.implementation, name: S.site.name, enabled: true, priority: 25, settings };
  };
  const readForm = () => { if (S.form) S.values = { ...S.values, ...S.form.values() }; };
  const key = () => JSON.stringify(item());
  const live = el("div", { role: "status", "aria-live": "polite", class: "stack-4" });

  // One test, shown in `into`. It never saves.
  const runTest = async (into) => {
    into.replaceChildren(el("p", { class: "muted", text: `Testing ${S.site.name}…` }));
    try {
      const r = await rxCall("indexers", "wizard-test", { item: item() }, `test ${S.site.name}`);
      if (!r) { into.replaceChildren(notice("info", "Not tested", "Reelix needs its password to test a site.")); return null; }
      S.test = r; S.tested = key();
      into.replaceChildren(notice(r.ok ? "success" : "danger", r.ok ? `${S.site.name} is ready` : `${S.site.name} is not ready`,
        r.ok ? "All three checks passed. Nothing is saved until the last step." : "Nothing was saved, and Reelix will not search this site yet. Your other sites are not affected."), swChecks(r.checks));
      announce(r.ok ? "All three checks passed" : "The test did not pass");
      return r;
    } catch (e) { into.replaceChildren(notice("danger", "Reelix could not test it", e.message)); return null; }
  };

  const go = async (id, { keepFocus = false } = {}) => {
    const steps = stepsNow();
    const index = Math.max(0, steps.findIndex((s) => s.id === id));
    const step = steps[index];
    const next = () => go(steps[index + 1].id);
    let onContinue = next;
    let continueText = index + 1 < steps.length ? `Continue to ${steps[index + 1].title}` : "Continue";
    const nodes = [];
    const result = el("div", { class: "stack-4" });

    if (step.id === "site") {
      const q = el("input", { class: "input", type: "search", id: "sw-q", value: S.query, autocomplete: "off" });
      const list = el("fieldset", { class: "option-cards" }, el("legend", { class: "visually-hidden", text: "Site" }));
      const count = el("p", { class: "small muted", "aria-live": "polite" });
      const draw = () => {
        S.query = q.value;
        const w = q.value.trim().toLowerCase();
        const found = sites.filter((c) => !w || `${c.name} ${c.description}`.toLowerCase().includes(w));
        const shown = found.slice(0, 40);
        count.textContent = found.length > shown.length ? `Showing ${shown.length} of ${found.length}. Type to narrow it down.` : `${found.length} found`;
        list.replaceChildren(list.firstChild, ...shown.map((c, n) => {
          const input = el("input", { type: "radio", name: "sw-site", id: `sw-site-${n}`, checked: S.site?.implementation === c.implementation });
          input.addEventListener("change", async () => { S.site = c; S.schema = null; S.values = {}; S.cookie = ""; S.test = null; S.categories = null; });
          return el("label", { class: "option-card", for: input.id }, input, el("strong", { text: c.name }),
            el("small", { text: `${SW_LOGIN[c.login] || ""}${have.has(c.implementation) ? ". Added already" : ""}` }), el("small", { text: c.description || "" }));
        }));
      };
      q.addEventListener("input", draw); draw();
      nodes.push(el("p", { class: "muted", text: "Reelix searches the sites you add for what you ask it to find. Each site has its own way of signing in, so the next steps change with your choice." }),
        field("Find a site", q, { required: true }), count, list);
      onContinue = async () => {
        if (!S.site) { setError(q, "Choose a site from the list"); q.focus(); return; }
        setError(q, "");
        try { S.schema = await rxCall("indexers", "schema", { implementation: S.site.implementation }, `show how ${S.site.name} is set up`); }
        catch (e) { setError(q, e.message); return; }
        if (!S.schema) return;
        S.form = null;
        go(stepsNow()[1].id);
      };
      continueText = "Continue";
    } else if (step.id === "account") {
      const yes = el("input", { type: "radio", name: "sw-account", id: "sw-yes", checked: S.account === "yes" });
      const no = el("input", { type: "radio", name: "sw-account", id: "sw-no", checked: S.account === "no" });
      yes.addEventListener("change", () => { S.account = "yes"; });
      no.addEventListener("change", () => { S.account = "no"; });
      const url = S.site.cookie?.site_url || S.site.info_url;
      nodes.push(el("p", { class: "muted", text: `${S.site.name} is a private site. Reelix can only search it as you.` }),
        el("fieldset", { class: "option-cards" }, el("legend", { class: "visually-hidden", text: "Account" }),
          el("label", { class: "option-card", for: "sw-yes" }, yes, el("strong", { text: "Yes, I have an account (recommended)" }), el("small", { text: "You are signed in to it in your browser now, or you can sign in." })),
          el("label", { class: "option-card", for: "sw-no" }, no, el("strong", { text: "No, I need to join" }), el("small", { text: "Opens the site's own sign-up page in a new tab. Come back here when you are in." }))),
        notice("info", S.site.login === "cookie" ? "Starboard never asks for your password on this site" : "Your password goes to Reelix only",
          S.site.login === "cookie" ? "You copy one cookie from your own browser in the next step. Reelix keeps it private and never shows it again." : "Reelix keeps it private and never shows it again."));
      onContinue = () => {
        if (S.account === "no" && url) window.open(url, "_blank", "noopener,noreferrer");
        next();
      };
    } else if (step.id === "cookie") {
      const hint = S.site.cookie?.names?.length ? `Starts with ${S.site.cookie.names[0]}=. ` : "";
      const area = el("textarea", { class: "input", rows: 3, id: "sw-cookie", spellcheck: "false", autocomplete: "off" });
      area.value = S.cookie;
      area.addEventListener("input", () => { S.cookie = area.value; setError(area, ""); });
      const browser = el("select", { class: "select", id: "sw-browser" }, Object.entries(SW_BROWSERS).map(([k, v]) => el("option", { value: k, text: v.name, selected: k === S.browser })));
      const how = el("div", {}, swCookieSteps(S.site, S.browser));
      browser.addEventListener("change", () => { S.browser = browser.value; how.replaceChildren(swCookieSteps(S.site, S.browser)); });
      const check = el("button", { type: "button", class: "btn" }, icon("circle-check"), "Test the cookie");
      const need = () => { if (!S.cookie.trim()) { setError(area, "Paste the cookie before you test it. The box is empty."); area.focus(); return false; } return true; };
      check.addEventListener("click", async () => { if (!need()) return; check.disabled = true; await runTest(result); check.disabled = false; check.focus(); });
      nodes.push(el("p", { class: "muted", text: "A cookie is a small note your browser keeps so the site knows it is you. Reelix sends it with each search. It lasts a while, then you copy a new one." }),
        field("Your browser", browser, { required: true }), how,
        field(S.site.cookie?.label || "Cookie", area, { required: true, hint: `${hint}Reelix keeps it private and never shows it again.` }),
        el("div", { class: "actions" }, check), el("div", { role: "status", "aria-live": "polite" }, result),
        el("p", { class: "help-links" }, helpButton("What is a cookie?", { body: el("div", { class: "stack-2" }, el("p", { text: "A cookie is a small piece of text a website gives your browser when you sign in. Sending it back tells the site it is you." }), el("p", { text: "Treat it like a password: do not share it. Reelix keeps it private, and Starboard never shows it again." })), title: "What is a cookie?" })));
      onContinue = () => { if (need()) next(); };
    } else if (step.id === "details") {
      S.form = rxSchemaForm(detailFields(), S.values);
      nodes.push(S.form.node);
      onContinue = () => { readForm(); next(); };
    } else if (step.id === "test") {
      readForm();
      const again = el("button", { type: "button", class: "btn" }, icon("refresh-cw"), "Test again");
      again.addEventListener("click", async () => { again.disabled = true; await runTest(result); again.disabled = false; again.focus(); fix(); });
      const cont = () => root.querySelector(".wizard__foot .btn--primary");
      const fix = () => { const b = cont(); if (b) b.textContent = S.test && !S.test.ok ? "Go back and fix it" : continueText; };
      nodes.push(el("div", { role: "status", "aria-live": "polite" }, result), el("div", { class: "actions" }, again),
        el("p", { class: "help-links" }, helpButton("What do these checks mean?", { body: el("div", { class: "stack-2" }, el("p", { text: "Reached the site: Reelix got an answer from the site." }), el("p", { text: "Signed in: the site accepted the sign-in you gave." }), el("p", { text: "Searched the site: Reelix asked for the site's newest titles and got them." })), title: "What do these checks mean?" })));
      if (S.test && S.tested === key()) { result.append(notice(S.test.ok ? "success" : "danger", S.test.ok ? `${S.site.name} is ready` : `${S.site.name} is not ready`, S.test.message), swChecks(S.test.checks)); }
      else queueMicrotask(async () => { await runTest(result); fix(); });
      queueMicrotask(fix);
      onContinue = () => { if (S.test?.ok) next(); };
    } else if (step.id === "categories") {
      const f = categoryField();
      const form = rxSchemaForm([f], { [f.name]: S.categories || undefined });
      nodes.push(el("p", { class: "muted", text: "Ticked categories are searched. Skip this step to search the site's usual categories." }), form.node);
      onContinue = () => { const v = form.values()[f.name]; S.categories = v?.length ? v : null; next(); };
    } else if (step.id === "check") {
      const row = (label, value, to) => el("li", {}, el("strong", { text: label }), el("span", { text: value }),
        to ? el("a", { href: "#", onclick: (e) => { e.preventDefault(); wizardReturn.to = "check"; go(to); } }, "Change", el("span", { class: "visually-hidden", text: ` ${label}` })) : null);
      const rows = [row("Site", S.site.name, S.editId ? null : "site")];
      if (S.site.login === "cookie" || S.site.login === "account") rows.push(row("Account", S.account === "yes" ? "You have an account" : "You joined the site", "account"));
      if (S.site.login === "cookie") rows.push(row("Cookie", "Tested and working. Kept private.", "cookie"));
      else if (stepsNow().some((s) => s.id === "details")) rows.push(row(S.site.login === "address" ? "Address" : "Sign in", "Tested and working. Kept private.", "details"));
      if (S.categories) rows.push(row("Categories", S.categories.join(", "), "categories"));
      nodes.push(el("ul", { class: "wizard-summary wizard-summary--check" }, rows), el("div", { role: "status", "aria-live": "polite" }, result));
      continueText = S.editId ? `Save ${S.site.name}` : `Add ${S.site.name} to Reelix`;
      onContinue = async (e) => {
        const b = e.currentTarget; b.disabled = true;
        result.replaceChildren(el("p", { class: "muted", text: `Adding ${S.site.name}…` }));
        try {
          const r = await rxCall("indexers", "wizard-save", { item: item() }, `add ${S.site.name}`);
          if (!r) { result.replaceChildren(); return; }
          if (!r.saved) { S.test = r; S.tested = key(); result.replaceChildren(notice("danger", `${S.site.name} is not ready, so it was not added`, r.message), swChecks(r.checks)); return; }
          done(r);
        } catch (err) { result.replaceChildren(notice("danger", "Not added", err.message)); }
        finally { if (b.isConnected) b.disabled = false; }
      };
    }
    step.nodes = nodes;
    const frame = wizardFrame({ root, steps, index, continueText,
      onBack: () => go(steps[index - 1].id), onSkip: () => { if (step.id === "categories") { S.categories = null; next(); } },
      onContinue: async (e) => { if (step.id === "test" && S.test && !S.test.ok) { go(S.site.login === "cookie" ? "cookie" : steps[index - 1].id); return; } await onContinue(e); } });
    if (!keepFocus) frame.heading.focus();
    return frame;
  };

  const done = (r) => {
    wizardReturn.to = "";
    const name = r.saved?.name || S.site.name;
    root.replaceChildren(el("section", { class: "panel stack-4", "aria-labelledby": "sw-done-h" },
      el("h2", { id: "sw-done-h", tabindex: "-1", text: `${name} is searching` }),
      notice("success", S.editId ? `${name} was saved` : `${name} was added to Reelix`, "It passed its test as it was saved."),
      el("ul", { class: "wizard-summary" }, el("li", {}, icon("circle-check"), el("span", { text: S.site.login === "cookie" ? "Site added, with a working cookie" : "Site added, and it passed its test" })),
        S.site.login === "cookie" ? el("li", {}, icon("clock"), el("span", { text: "A cookie runs out after a while. Copy a new one here when the site says it needs your attention." })) : null),
      el("div", { class: "wizard__foot" }, el("a", { class: "btn btn--primary", href: "settings-indexers.html#rx-indexers", text: "Go to Indexers" }),
        el("button", { type: "button", class: "btn", onclick: () => location.reload() }, "Add another site"))));
    $("#sw-done-h").focus();
    announce(`${name} was added`);
  };

  // Set up again (DASH-936): opened from Sites to search with ?edit=<id>, it starts at the site's own first question and saves over it.
  const edit = new URLSearchParams(location.search).get("edit");
  const saved = edit ? (data.items || []).find((i) => String(i.id) === edit) : null;
  if (saved) {
    S.site = sites.find((c) => c.implementation === saved.implementation) || (data.catalogue || []).find((c) => c.implementation === saved.implementation);
    if (S.site) {
      try { S.schema = await rxCall("indexers", "schema", { implementation: S.site.implementation }, `show how ${S.site.name} is set up`); } catch (e) { S.schema = null; }
      S.site = { ...S.site, name: saved.name };
      S.editId = saved.id;
      S.values = Object.fromEntries(Object.entries(saved.settings || {}).filter(([, v]) => v !== "********" && v !== ""));
      return go(stepsNow()[0].id);
    }
  }
  go("site");
}
document.addEventListener("DOMContentLoaded", () => { if ($("#site-wizard")) startSiteWizard(); });
