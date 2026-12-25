// Settings, Apps and plug-ins, Reelix.

// Reelix's settings moved to the page of their job (DASH-779, 25 December 2026). An older link to a section of this
// page opens that section where it is now.
const RX_MOVED = { indexers: "settings-indexers.html", sitelist: "settings-indexers.html", search: "settings-indexers.html",
  downloadclients: "settings-download-apps.html", mappings: "settings-download-apps.html", direct: "settings-download-apps.html",
  basics: "settings-quality.html", quality: "settings-quality.html", information: "settings-quality.html",
  folders: "settings-folders.html", mediaservers: "settings-jellyfin.html", importlists: "settings-general-lists.html",
  radio: "settings-radio.html", requests: "settings-people.html", people: "settings-people.html",
  notifications: "settings-general-alerts.html", library: "settings-reelix-extras.html", files: "settings-reelix-extras.html",
  subtitles: "settings-reelix-extras.html", tags: "settings-reelix-extras.html", books: "settings-reelix-extras.html",
  music: "settings-reelix-extras.html" };
(() => {
  const m = /^#rx-([a-z]+?)(-h)?$/.exec(location.hash);
  if (m && RX_MOVED[m[1]]) location.replace(`/${RX_MOVED[m[1]]}${location.search}#rx-${m[1]}`);  // ?panel=1 stays: a slide-out opens it too
})();

// Where each of Reelix's settings is now: the registry's rows for Reelix (settings-home.js draws them), and Lock Reelix
// settings, which ends the sign-in kept for this visit.
function reelixPlaces() {
  const rows = el("div", { class: "stack-2" }, SharedComponents.wait("Loading the list of settings"));
  const lock = el("div", { class: "actions" });
  fetch("/settings-registry.json").then((r) => r.json()).then((reg) => {
    rows.replaceChildren(homeRows(reg, reg.items.filter((i) => i.owner === "reelix" && i.id !== "reelix"), true));
  }).catch(() => rows.replaceChildren(notice("danger", "Could not load the list of settings", "Reload the page to try again.")));
  api("/api/reelix/admin/about").then((a) => {
    if (!a.held) return;
    const said = el("p", { class: "small muted", "aria-live": "polite" });
    const b = el("button", { type: "button", class: "btn" }, icon("lock"), "Lock Reelix's settings");
    b.addEventListener("click", async () => {
      try { await api("/api/reelix/admin/visit/forget", { method: "POST", body: {} }); b.remove(); said.textContent = "Locked. Reelix asks for its password again next time."; }
      catch (err) { said.textContent = err.message; }
    });
    lock.replaceChildren(b, said);
  }).catch(() => {});
  return section("rx-places", "Reelix's settings", "Each of Reelix's settings is on the page of the job it does. Reelix asks for its password once for each visit.", rows, lock);
}

// Settings, Reelix: which version runs, and switching either way (stack.switch_reelix). Both versions use the same
// settings folder, so the library, users and settings stay. Reelix's own settings are in reelix-settings.js.
async function startReelix() {
  const root = $("#reelix-sections");
  let d;
  try { d = await api("/api/reelix/editions"); } catch (e) { root.replaceChildren(notice("danger", "Could not read the Reelix versions", e.message)); root.removeAttribute("aria-busy"); return; }
  const names = Object.fromEntries(d.editions.map((e) => [e.key, e.name]));
  const status = el("div", { class: "stack-2", "aria-live": "polite" });
  let body;
  if (!d.can_switch) {
    body = [notice("info", "Reelix was not installed here by Starboard",
      "Starboard switches the version only for a Reelix that Install apps set up. For your own Reelix, change its image in your Compose file: ghcr.io/themightytrex/reelix:lite, or ghcr.io/themightytrex/reelix:full for YouTube and Spotify downloads.")];
  } else {
    let want = d.editions.find((e) => e.key !== d.current && e.available)?.key || "";
    const now = el("strong", { text: names[d.current] || d.image });
    const cards = el("fieldset", {}, el("legend", { class: "visually-hidden", text: "Version" }),
      el("div", { class: "option-cards" }, d.editions.map((e) => {
        const radio = el("input", { type: "radio", name: "reelix-edition", value: e.key, checked: e.key === d.current, disabled: !e.available && e.key !== d.current });
        radio.addEventListener("change", () => { want = e.key; button.textContent = `Switch to ${names[e.key]}`; button.disabled = e.key === d.current; });
        const note = e.key === d.current ? "In use now" : !e.available ? "Cannot be downloaded now" : e.recommended ? "Recommended" : "";
        return el("label", { class: "option-card" }, radio, el("strong", { text: e.name }), el("small", { text: e.about }), el("small", { class: "muted", text: note }));
      })));
    const password = el("input", { class: "input", type: "password", autocomplete: "current-password", required: true });
    const button = el("button", { type: "submit", class: "btn btn--primary", text: "Switch", disabled: true });
    const form = el("form", { novalidate: true }, el("div", { class: "form-stack" }, cards,
      field("Your Starboard password", password, { required: true, hint: "Switching downloads the other version and restarts Reelix, which takes a minute or two." })),
      el("div", { class: "actions" }, button));
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      setError(password, "");
      if (!want || want === d.current) return;
      if (!password.value) { setError(password, NEED_PASSWORD); password.focus(); return; }
      button.disabled = true;
      status.replaceChildren(el("p", { class: "muted", text: `Switching to ${names[want]}…` }));
      let r;
      try { r = await api("/api/reelix/edition", { method: "POST", body: { edition: want, password: password.value } }); }
      catch (err) {
        button.disabled = false;
        status.replaceChildren();
        if (err.status === 401 || err.status === 429) { setError(password, err.message); password.focus(); }
        else status.replaceChildren(notice("danger", "Reelix was not switched", err.message));
        return;
      }
      password.value = "";
      d.current = want;
      now.textContent = names[want];
      $$("[name=reelix-edition]").forEach((x) => { x.closest("label").querySelector("small.muted").textContent = x.value === want ? "In use now" : ""; });
      if (!r.started) {
        status.replaceChildren(notice("info", "One step on the server", "Starboard changed Reelix's version but cannot start apps itself. Run this in a terminal on the server:"),
          el("pre", { class: "code-block", text: r.command }), copyButton(r.command, "Copy the command"));
        return;
      }
      for (;;) {
        await new Promise((res) => setTimeout(res, 3000));
        await visible();
        const j = await api("/api/stack/job").catch(() => ({}));
        if (!j.finished) continue;
        status.replaceChildren(j.ok ? notice("success", `${names[want]} is running`, "Your library, users and settings are as they were.")
          : notice("danger", "Reelix did not start", "The details follow. The old Compose file is kept in data/stack, next to the new one."),
        j.ok ? "" : el("pre", { class: "code-block", text: j.log || "" }));
        if (j.ok) setTimeout(() => startReelix(), 1500);
        return;
      }
    });
    body = [el("p", {}, "Now: ", now), form];
  }
  // A set-up that did not finish (8 November 2026): Reelix's admin account, Starboard's key, folders and download
  // apps, made with the same password as Starboard (reelix_setup.set_up, /api/reelix/setup).
  const setupParts = [];
  if (d.needs_setup) {
    const pw = el("input", { class: "input", type: "password", autocomplete: "current-password", required: true });
    const go = el("button", { type: "submit", class: "btn btn--primary", text: "Finish setting up Reelix" });
    const said = el("div", { class: "stack-2", "aria-live": "polite" });
    const form = el("form", { novalidate: true }, el("div", { class: "form-stack" },
      field("Your Starboard password", pw, { required: true, hint: "Reelix's admin account gets the same password as Starboard, so one password opens both. It is used for this and not kept." })),
      el("div", { class: "actions" }, go));
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      setError(pw, "");
      if (!pw.value) { setError(pw, NEED_PASSWORD); pw.focus(); return; }
      go.disabled = true;
      said.replaceChildren(el("p", { class: "muted", text: "Setting up Reelix…" }));
      let r;
      try { r = await api("/api/reelix/setup", { method: "POST", body: { password: pw.value } }); }
      catch (err) {
        go.disabled = false; said.replaceChildren();
        if (err.status === 401 || err.status === 429) { setError(pw, err.message); pw.focus(); }
        else said.replaceChildren(notice("danger", "Reelix is not set up yet", err.message));
        return;
      }
      pw.value = "";
      said.replaceChildren(notice("success", "Reelix is set up", (r.done || []).join(". ")));
      announce("Reelix is set up");
      setTimeout(() => startReelix(), 4000);
    });
    setupParts.push(section("rx-setup", "Finish setting up Reelix", "Reelix runs, but its set-up did not finish: its admin account, Starboard's key, its folders and its download apps.",
      form, said));
  }
  root.replaceChildren(...setupParts,
    section("rx-version", "Version", "Which Reelix runs is part of your install: change it, and the rest of your install, on Settings, Your install.",
      el("p", {}, "Now: ", el("strong", { text: names[d.current] || d.image || "Not installed by Starboard" })),
      el("div", { class: "actions" }, el("a", { class: "btn", href: "/settings-install.html" }, icon("layers"), "Open Your install"))),
    reelixPlaces());  // where each of Reelix's settings is (DASH-779)
  root.removeAttribute("aria-busy");
}
