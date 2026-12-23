// Tdarr (owner, 10 November 2026, DASH-306; a plug-in, so no Settings, Apps tab since DASH-584): Tdarr's basic choices from Starboard, which gives Tdarr
// its key, so nobody signs in to Tdarr. Libraries, what it does, how many at once and when; what it has done so far.
// The same choices are the Settings topic of the Tdarr plug-in's page (owner, 13 November 2026: "Your plug-ins needs
// to take into account a settings page"), drawn there by tdDraw(said, box, true) inside that page's own section.

// Settings pattern 1: a heading, one line about it, then the content.
function tdSection(id, title, desc, ...content) {
  return el("section", { class: "settings-section", "aria-labelledby": `${id}-h` },
    el("div", { class: "settings-section__head" }, el("h2", { id: `${id}-h`, text: title }), desc ? el("p", { class: "small muted", text: desc }) : null),
    ...content.filter(Boolean));
}

async function tdDraw(said, box = $("#tdarr-sections"), inPlugin = false) {
  const again = (words) => tdDraw(words, box, inPlugin);
  let s;
  try { s = await api("/api/tdarr"); }
  catch (e) {
    // Not installed (DASH-427): no Tdarr on Apps, for instance after its plug-in was removed. Offer the plug-in.
    if (e.data?.reason === "not_installed") {
      box.removeAttribute("aria-busy");
      const add = el("a", { class: "btn btn--primary", href: "/settings-plugins-catalogue.html" }, icon("plus"), "Add the Tdarr plug-in");
      box.replaceChildren(notice("info", "Tdarr is not installed", "Starboard has no Tdarr on Apps, so there is nothing to set here. Add the Tdarr plug-in from the Catalogue to install it again.", add));
      return;
    }
    // No key yet: Starboard gives Tdarr one (Tdarr restarts once), so nobody signs in to Tdarr.
    const go = el("button", { type: "button", class: "btn btn--primary" }, icon("link"), "Connect Tdarr");
    go.addEventListener("click", async () => {
      go.disabled = true;
      go.textContent = "Connecting… Tdarr restarts once";
      // Tdarr restarts to take its key and needs a little while to answer again (owner's server, 12 November 2026:
      // the first try asked too soon), so wait for it, up to 90 seconds.
      try {
        await api("/api/services/read-keys", { method: "POST" });
        go.textContent = "Waiting for Tdarr to restart…";
        let ok = false;
        for (let i = 0; i < 30 && !ok; i += 1) {
          try { await api("/api/tdarr"); ok = true; } catch { await new Promise((r) => setTimeout(r, 3000)); }
        }
        if (!ok) throw new Error("Tdarr did not answer after restarting. Check it is running in Apps, then try again.");
        again("Connected. Starboard keeps Tdarr's key");
      }
      catch (err) { problem(err.message, go); go.disabled = false; go.textContent = "Connect Tdarr"; }
    });
    box.removeAttribute("aria-busy");
    box.replaceChildren(notice("info", "Tdarr is not connected yet", "Connect gives Tdarr a key Starboard keeps, so you never sign in to Tdarr; it restarts once.", go));
    return;
  }
  // Every choice applies at once and says so beside itself (settings pattern 2): there is nothing to type here. Drawn
  // by the shared settings renderer from Tdarr's schema (settings-schema.js, DASH-856).
  let form;
  try { form = await schemaForm({ app: "tdarr", page: "choices", heading: inPlugin ? 3 : 2, id: "td", what: "change what Tdarr does" }); }
  catch (e) { box.removeAttribute("aria-busy"); box.replaceChildren(notice("danger", "Tdarr's settings could not be read", e.message)); return; }
  const done = el("dl", { class: "facts" }, ...[["Files Tdarr knows", s.files], ["Converted", s.converted], ["Checked", s.checked],
    ["Space saved", `${s.saved_gb} GB`]].flatMap(([k, v]) => [el("dt", { text: k }), el("dd", { text: String(v) })]));
  box.removeAttribute("aria-busy");
  const others = s.other_libraries.length ? `Tdarr also has libraries you made yourself: ${s.other_libraries.join(", ")}. Starboard leaves them as they are.` : null;
  if (inPlugin) {  // inside the plug-in page's Settings section: its heading and line are already there
    box.replaceChildren(...[said ? notice("success", said, "") : null, form, el("h3", { text: "So far" }),
      others ? el("p", { class: "small muted", text: others }) : null, done].filter(Boolean));
    return;
  }
  box.replaceChildren(...[
    said ? notice("success", said) : null,
    form,
    tdSection("td-done", "So far", others, done)].filter(Boolean));  // replaceChildren would write an empty notice as "null"
}

// DASH-864: the shared parts below (scan, pause, try failed files again) draw their sections with settings-core's
// section(), which this page does not load; the same settings pattern 1 stands in for it.
if (typeof section === "undefined") globalThis.section = tdSection;
if ($("#tdarr-sections")) startPage().then(() => tdDraw()).then(() => globalThis.startSharedPages?.());  // the plug-in page draws it itself
